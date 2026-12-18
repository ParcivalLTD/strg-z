// In-browser stand-in for the backend, enabled with `?mock=1`. Same interface as the
// HTTP client; it simulates the journal, rewinds, holds, confirmations and conflicts.
import type { Action, Api, DemoKind, Status, StreamHandlers } from './api'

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

function draftFor(kind: DemoKind, n: number): Draft {
  switch (kind) {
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
  let rewinding = false
  let conflictArmed = false // the first calendar event after load/reset gets "edited by a person"
  const flagged = new Set<number>()
  const compensation = new Map<number, string>()
  const counters: Record<DemoKind, number> = { event: 0, post: 0, payment: 0, email: 0 }
  const subs = new Set<StreamHandlers>()

  const emit = (fn: (h: StreamHandlers) => void) => subs.forEach((h) => fn(h))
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
      return clone(add(draftFor(kind, counters[kind]++)))
    },
    async reset() {
      await sleep(LATENCY_MS)
      actions = []
      nextId = 1
      conflictArmed = false
      flagged.clear()
      compensation.clear()
      emit((h) => h.reset())
      return {}
    },
    subscribe(h) {
      subs.add(h)
      h.conn('connecting')
      const t = setTimeout(() => {
        h.conn('live')
        h.hello(iso(Date.now()))
      }, LATENCY_MS)
      return () => {
        clearTimeout(t)
        subs.delete(h)
      }
    },
  }
  return api
}
