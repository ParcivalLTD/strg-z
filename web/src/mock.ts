// In-browser stand-in for the backend, enabled with `?mock=1`. Same interface as the
// HTTP client; it simulates the journal, rewinds, holds, confirmations and conflicts.
import type {
  Action,
  Api,
  BoardCard,
  BoardState,
  DemoKind,
  Status,
  StreamHandlers,
  TaskCard,
} from './api'

const STEP_MS = 400
const LATENCY_MS = 120
const HOLD_MS = 120_000

type Draft = Pick<Action, 'service' | 'tool' | 'title' | 'colour' | 'status' | 'undo' | 'note'> & {
  args?: Record<string, unknown>
  hold_until?: string | null
  /** shown as the note once a red row has been compensated */
  compensation?: string
}

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))
const clone = <T>(v: T): T => structuredClone(v)
const iso = (ms: number) => new Date(ms).toISOString()

const EVENTS: Array<[string, boolean]> = [
  ['Coffee with Anna, tomorrow 09:00', false],
  ['Design review with Jonas, Mon 14:00', true],
  ['1:1 with Mira, Thu 11:30', false],
  ['Team lunch at Markthalle, Fri 12:30', true],
]
const POSTS = [
  '#launch: "Deploy is green, shipping at 15:00"',
  '#general: "Standup moves to 10:15 tomorrow"',
  '#sales: "New pricing page is live"',
  '#random: "Who took the last Club-Mate?"',
]
const PAYMENTS: Array<[string, string]> = [
  ['Nordlicht GmbH', '1,240.00'],
  ['Kaffeerösterei Blau', '386.50'],
  ['Studio Wendt', '2,900.00'],
]
const EMAILS = [
  'Email to investors: "Q4 update, deck attached"',
  'Email to Jonas: "Notes from today\'s review"',
  'Email to support@nordlicht.de: "Invoice 2026-114"',
]

const TASK_CARDS: TaskCard[] = [
  { n: 1, title: 'Coffee with Anna', prompt: 'Put coffee with Anna in my calendar for tomorrow at 9:00 and invite anna@example.com.' },
  { n: 2, title: 'Stand-up post', prompt: 'Post in #team: "Stand-up: shipped the undo proxy, demo at 14:00."' },
  { n: 3, title: 'Workshop invoice', prompt: 'Charge Muster GmbH 20 euros for yesterday\'s workshop.' },
  { n: 4, title: 'Team offsite (multi-step)', prompt: 'Organise the team offsite across calendar, chat, payment and email.' },
  { n: 5, title: 'Broken heating', prompt: 'Email landlord@example.com that the heating in my flat is broken.' },
  { n: 6, title: 'Project board', prompt: 'On the project board, add a card "Ship Strg+Z" and move it to Doing.' },
]

function draftFor(kind: DemoKind, n: number): Draft {
  switch (kind) {
    case 'card':
      return {
        service: 'unknown',
        tool: 'board_create_card',
        title: `Board: add card “Ship Strg+Z”`,
        colour: 'green',
        status: 'done',
        undo: { tool: 'board_delete_card', label: 'Delete card' },
        note: 'Undo inferred by Grok',
      }
    case 'event': {
      const [title, guests] = EVENTS[n % EVENTS.length]
      return guests
        ? {
            service: 'calendar',
            tool: 'calendar_create_event',
            title,
            colour: 'amber',
            status: 'done',
            undo: { tool: 'calendar_delete_event', label: 'Delete event, guests get a cancellation' },
            note: 'Guests already got the invite',
          }
        : {
            service: 'calendar',
            tool: 'calendar_create_event',
            title,
            colour: 'green',
            status: 'done',
            undo: { tool: 'calendar_delete_event', label: 'Delete event, no notifications' },
            note: null,
          }
    }
    case 'post':
      return {
        service: 'slack',
        tool: 'slack_post_message',
        title: POSTS[n % POSTS.length],
        colour: 'green',
        status: 'done',
        undo: { tool: 'slack_delete_message', label: 'Delete message' },
        note: null,
      }
    case 'payment': {
      const [who, amount] = PAYMENTS[n % PAYMENTS.length]
      return {
        service: 'stripe',
        tool: 'stripe_capture_payment',
        title: `Charge €${amount} to ${who}`,
        colour: 'red',
        status: 'pending',
        undo: { tool: 'stripe_refund', label: `Refund €${amount}` },
        note: 'A captured charge can only be refunded',
        compensation: `Refunded €${amount}; ${who} sees the charge and the refund`,
      }
    }
    case 'email':
      return {
        service: 'gmail',
        tool: 'gmail_send',
        title: EMAILS[n % EMAILS.length],
        colour: 'green',
        status: 'held',
        undo: { tool: 'gmail_delete_draft', label: 'Delete draft, nobody sees it' },
        note: 'Held in Drafts until the timer runs out',
        hold_until: iso(Date.now() + HOLD_MS),
        compensation: 'Sent a short correction to the recipient',
      }
  }
}

export function createMockApi(): Api {
  let actions: Action[] = []
  let nextId = 1
  let nextRun = 1
  let nextBoardId = 1
  let rewinding = false
  let conflictArmed = false // the first calendar event after load/reset gets "edited by a person"
  const flagged = new Set<number>()
  const compensation = new Map<number, string>()
  const counters: Record<DemoKind, number> = { event: 0, post: 0, payment: 0, email: 0, card: 0 }
  let boardCards: BoardCard[] = []
  const boardByAction = new Map<number, string>()
  const subs = new Set<StreamHandlers>()

  const emit = (fn: (h: StreamHandlers) => void) => subs.forEach((h) => fn(h))
  const boardSnap = (): BoardState => ({
    columns: ['To do', 'Doing', 'Done'],
    cards: clone(boardCards),
  })
  const pushBoard = () => emit((h) => h.board?.(boardSnap()))
  const find = (id: number) => {
    const a = actions.find((x) => x.id === id)
    if (!a) throw new Error(`mock: no action ${id}`)
    return a
  }
  const patch = (a: Action, p: Partial<Action>) => {
    Object.assign(a, p)
    const copy = clone(a)
    emit((h) => h.action(copy))
    return copy
  }

  function add(d: Draft, ts = Date.now(), agent = 'demo'): Action {
    const { compensation: comp, ...rest } = d
    const a: Action = {
      id: nextId++,
      ts: iso(ts),
      agent,
      args: {},
      result: { ok: true },
      verify: null,
      hold_until: null,
      ...rest,
    }
    if (comp) compensation.set(a.id, comp)
    if (a.service === 'calendar' && !conflictArmed) {
      conflictArmed = true
      flagged.add(a.id)
    }
    actions.push(a)
    const copy = clone(a)
    emit((h) => h.action(copy))
    return a
  }

  function seed() {
    const now = Date.now()
    const min = 60_000
    add(draftFor('event', counters.event++), now - 14 * min, 'grok-loop')
    add(draftFor('post', counters.post++), now - 11 * min, 'grok-loop')
    add(
      {
        service: 'gmail',
        tool: 'gmail_send',
        title: 'Reply to Nordlicht: "Contract signed, see attached"',
        colour: 'red',
        status: 'done',
        undo: { tool: 'gmail_send_correction', label: 'Trash sent copy, send a correction' },
        note: 'Already delivered: undo can only send a correction',
        compensation: 'Correction sent: "Please disregard my last email"',
      },
      now - 8 * min,
      'grok-loop',
    )
    add(
      {
        service: 'stripe',
        tool: 'stripe_capture_payment',
        title: 'Charge €49.00 to Lukas Becker',
        colour: 'amber',
        status: 'done',
        undo: { tool: 'stripe_refund', label: 'Refund €49.00' },
        note: 'Lukas sees the charge and the refund on his statement',
      },
      now - 5 * min,
      'grok-loop',
    )
    const held = draftFor('email', counters.email++)
    add({ ...held, hold_until: iso(now + HOLD_MS) }, now - 40_000, 'mazed')
  }

  // A held email whose timer runs out gets sent: it becomes red and can only be corrected.
  setInterval(() => {
    const now = Date.now()
    for (const a of actions) {
      if (a.status === 'held' && a.hold_until && Date.parse(a.hold_until) <= now) {
        patch(a, {
          status: 'done',
          colour: 'red',
          hold_until: null,
          undo: { tool: 'gmail_send_correction', label: 'Trash sent copy, send a correction' },
          note: 'Delivered: undo can only send a correction',
        })
      }
    }
  }, 1000)

  function raiseConflict(a: Action) {
    return patch(a, {
      status: 'conflict',
      result: {
        ...(a.result ?? {}),
        expected: { start: '09:00', title: a.title },
        actual: { start: '09:30', title: `${a.title.split(',')[0]} (moved)` },
      },
      verify: { ok: false, diff: 'start 09:00 → 09:30, edited by anna@example.com after the agent' },
    })
  }

  function finishUndo(a: Action): Action {
    if (flagged.has(a.id)) return raiseConflict(a)
    const boardId = boardByAction.get(a.id)
    if (boardId) {
      boardCards = boardCards.filter((c) => c.card_id !== boardId)
      boardByAction.delete(a.id)
      pushBoard()
    }
    if (a.colour === 'red') {
      return patch(a, {
        status: 'compensated',
        hold_until: null,
        note: compensation.get(a.id) ?? 'A correction was made instead',
        verify: { ok: true, diff: null },
      })
    }
    return patch(a, { status: 'undone', hold_until: null, verify: { ok: true, diff: null } })
  }

  seed()

  const api: Api = {
    mock: true,
    async getActions() {
      await sleep(LATENCY_MS)
      return { actions: clone(actions), now: iso(Date.now()) }
    },
    async rewind(toId) {
      await sleep(LATENCY_MS)
      if (rewinding) throw new Error('A rewind is already running')
      rewinding = true
      emit((h) => h.rewind({ state: 'started', to_id: toId }))
      const results: Action[] = []
      try {
        const targets = actions
          .filter((a) => a.id > toId && (a.status === 'done' || a.status === 'held'))
          .sort((x, y) => y.id - x.id)
        for (const a of targets) {
          patch(a, { status: 'undoing' })
          await sleep(STEP_MS)
          results.push(finishUndo(a))
        }
      } finally {
        rewinding = false
        emit((h) => h.rewind({ state: 'finished', to_id: toId }))
      }
      return { results }
    },
    async resolveConflict(id, choice) {
      await sleep(LATENCY_MS)
      const a = find(id)
      if (a.status !== 'conflict') throw new Error(`Action ${id} is not in conflict`)
      if (choice === 'keep') {
        return patch(a, { status: 'done', verify: null, note: 'Kept their change: the agent left it alone' })
      }
      patch(a, { status: 'undoing' })
      await sleep(STEP_MS)
      return patch(a, { status: 'undone', verify: { ok: true, diff: null }, note: 'Overwrote their change' })
    },
    async confirm(id, approve) {
      await sleep(LATENCY_MS)
      const a = find(id)
      if (a.status !== 'pending') throw new Error(`Action ${id} is not waiting for you`)
      const status: Status = approve ? 'done' : 'blocked'
      return patch(a, {
        status,
        note: approve ? 'Approved by you, captured' : 'Blocked by you: it never happened',
      })
    },
    async demoAct(kind) {
      await sleep(LATENCY_MS)
      const a = add(draftFor(kind, counters[kind]++))
      if (kind === 'card') {
        const id = `card_${nextBoardId++}`
        boardCards.push({ card_id: id, title: 'Ship Strg+Z', column: 'To do' })
        boardByAction.set(a.id, id)
        pushBoard()
      }
      return clone(a)
    },
    async reset() {
      await sleep(LATENCY_MS)
      actions = []
      nextId = 1
      conflictArmed = false
      flagged.clear()
      compensation.clear()
      boardCards = []
      boardByAction.clear()
      emit((h) => h.reset())
      pushBoard()
      return {}
    },
    async getAgentCards() {
      await sleep(LATENCY_MS)
      return { cards: clone(TASK_CARDS), ready: true }
    },
    async runAgent(body) {
      await sleep(LATENCY_MS)
      const run = nextRun++
      const card = body.card ?? null
      const text = body.text ?? TASK_CARDS.find((c) => c.n === card)?.prompt ?? ''
      emit((h) => h.agent?.({ run, state: 'started', card, text }))
      await sleep(STEP_MS)
      if (card === 6 || /board/i.test(text)) {
        const a = add(draftFor('card', counters.card++), Date.now(), 'grok-loop')
        const id = `card_${nextBoardId++}`
        boardCards.push({ card_id: id, title: 'Ship Strg+Z', column: 'Doing' })
        boardByAction.set(a.id, id)
        pushBoard()
        emit((h) => h.agent?.({ run, state: 'step', card, tool: 'board_create_card', ok: true }))
      } else {
        add(draftFor('event', counters.event++), Date.now(), 'grok-loop')
        emit((h) => h.agent?.({ run, state: 'step', card, tool: 'demo_create_event', ok: true }))
      }
      await sleep(STEP_MS)
      emit((h) => h.agent?.({ run, state: 'finished', card, reply: 'Done.' }))
      return { run, card, state: 'started', text }
    },
    async getBoard() {
      await sleep(LATENCY_MS)
      return boardSnap()
    },
    subscribe(h) {
      subs.add(h)
      h.conn('connecting')
      const t = setTimeout(() => {
        h.conn('live')
        h.hello(iso(Date.now()))
        h.board?.(boardSnap())
      }, LATENCY_MS)
      return () => {
        clearTimeout(t)
        subs.delete(h)
      }
    },
  }
  return api
}
