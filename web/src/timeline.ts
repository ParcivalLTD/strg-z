// Timeline state: the journal mirrored from the backend, plus rewind progress.
import { computed, reactive, ref, shallowRef } from 'vue'
import { describe } from './describe'
import {
  api,
  type Action,
  type AgentEvent,
  type BoardState,
  type Colour,
  type ConflictChoice,
  type ConnState,
  type DemoKind,
  type TaskCard,
} from './api'

/** Rows a rewind acts on (contract: "status is done or held"). */
export const rewindable = (a: Action) => a.status === 'done' || a.status === 'held'

const byId = reactive(new Map<number, Action>())
export const conn = ref<ConnState>('connecting')
/** server clock minus local clock, so countdowns follow `hold_until` on the server's clock */
const skew = ref(0)
export const now = ref(Date.now())
setInterval(() => (now.value = Date.now() + skew.value), 250)

/** Six task cards from GET /api/agent/cards; null until loaded. */
export const taskCards = ref<TaskCard[] | null>(null)
export const agentReady = ref(false)
/** Live agent run from SSE `agent` events — drives the spinner on the clicked card. */
export const agentRun = ref<AgentEvent | null>(null)
export const agentRunning = computed(
  () => agentRun.value?.state === 'started' || agentRun.value?.state === 'step',
)

const EMPTY_BOARD: BoardState = { columns: ['To do', 'Doing', 'Done'], cards: [] }
export const board = ref<BoardState>(EMPTY_BOARD)

export const toast = shallowRef<{ text: string; kind: 'info' | 'error'; key: number } | null>(null)
let toastTimer: ReturnType<typeof setTimeout> | undefined
export function say(text: string, kind: 'info' | 'error' = 'info') {
  toast.value = { text, kind, key: Date.now() }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = null), kind === 'error' ? 6000 : 5000)
}

/** Oldest first, by id (timeline order). */
export const actions = computed(() => [...byId.values()].sort((a, b) => a.id - b.id))

/** Slider position: stops up to and including the newest action still rewindable. */
export const position = computed(() => {
  const list = actions.value
  for (let i = list.length - 1; i >= 0; i--) if (rewindable(list[i])) return i + 1
  return 0
})

export const inEffect = computed(() => {
  const c: Record<Colour, number> = { green: 0, amber: 0, red: 0 }
  for (const a of actions.value) if (rewindable(a)) c[a.colour]++
  return c
})

export const agent = computed(() => actions.value.at(-1)?.agent ?? null)

/** The running rewind: target `to_id` and the ids it will walk. */
export const rewinding = ref<{ toId: number; targets: number[] } | null>(null)
export const rewindProgress = computed(() => {
  const r = rewinding.value
  if (!r || r.targets.length === 0) return { done: 0, total: 0 }
  const done = r.targets.filter((id) => {
    const a = byId.get(id)
    return !a || !(rewindable(a) || a.status === 'undoing')
  }).length
  return { done, total: r.targets.length }
})

function upsert(a: Action) {
  byId.set(a.id, a)
}

function syncClock(iso: string) {
  const t = Date.parse(iso)
  if (!Number.isNaN(t)) skew.value = t - Date.now()
}

async function load() {
  try {
    const { actions: list, now: serverNow } = await api.getActions()
    syncClock(serverNow)
    byId.clear()
    list.forEach(upsert)
    // A rewind finished while we were disconnected.
    if (rewinding.value && !list.some((a) => a.status === 'undoing')) rewinding.value = null
  } catch (e) {
    say(`Couldn’t load the history: ${(e as Error).message}`, 'error')
  }
}

async function loadCards() {
  try {
    const { cards, ready } = await api.getAgentCards()
    taskCards.value = cards
    agentReady.value = ready
  } catch {
    taskCards.value = taskCards.value ?? []
    agentReady.value = false
  }
}

async function loadBoard() {
  try {
    board.value = await api.getBoard()
  } catch {
    board.value = EMPTY_BOARD
  }
}

function onAgent(e: AgentEvent) {
  agentRun.value = e
  if (e.state === 'finished' || e.state === 'failed') {
    if (e.state === 'failed' && e.error) say(`Grok stopped: ${e.error}. Nothing else changed.`, 'error')
    // Keep the finished/failed state briefly so the spinner can settle, then clear.
    setTimeout(() => {
      if (agentRun.value?.run === e.run) agentRun.value = null
    }, 1200)
  }
}

function beginRewind(toId: number) {
  if (rewinding.value?.toId === toId) return
  rewinding.value = { toId, targets: actions.value.filter((a) => a.id > toId && rewindable(a)).map((a) => a.id) }
}

export function connect() {
  load()
  loadCards()
  loadBoard()
  return api.subscribe({
    conn: (s) => (conn.value = s),
    hello: (iso) => {
      syncClock(iso)
      load() // resync anything missed while the stream was down
      loadBoard()
    },
    action: upsert,
    reset: () => {
      byId.clear()
      rewinding.value = null
      agentRun.value = null
      board.value = EMPTY_BOARD
    },
    rewind: (e) => {
      if (e.state === 'started') beginRewind(e.to_id)
      else rewinding.value = null
    },
    agent: onAgent,
    board: (b) => {
      board.value = b
    },
  })
}

/** Rewind every action after `toId` (0 = everything). */
export async function rewindTo(toId: number) {
  if (rewinding.value) return
  if (!actions.value.some((a) => a.id > toId && rewindable(a))) return
  beginRewind(toId)
  try {
    const { results } = await api.rewind(toId)
    results?.forEach(upsert)
    const n = results?.filter((r) => r.status === 'undone' || r.status === 'compensated').length ?? 0
    if (n) say(`${n} ${n === 1 ? 'change' : 'changes'} undone`)
  } catch (e) {
    say(`Couldn’t undo: ${(e as Error).message}`, 'error')
  } finally {
    rewinding.value = null
  }
}

/** Ctrl+Z: undo the newest action still in effect. */
export function undoLast() {
  const list = actions.value
  const k = position.value
  if (k === 0 || rewinding.value) return
  say(`Undoing: ${describe(list[k - 1])}`)
  rewindTo(k >= 2 ? list[k - 2].id : 0)
}

async function guarded<T>(what: string, p: () => Promise<T>) {
  try {
    const r = await p()
    if (r && typeof r === 'object' && 'id' in r && 'status' in r) upsert(r as unknown as Action)
    return r
  } catch (e) {
    say(`${what} failed: ${(e as Error).message}`, 'error')
  }
}

export const confirm = (id: number, approve: boolean) => guarded('Confirm', () => api.confirm(id, approve))
export const resolveConflict = (id: number, choice: ConflictChoice) =>
  guarded('Resolve', () => api.resolveConflict(id, choice))
export const demoAct = (kind: DemoKind) => guarded('Demo action', () => api.demoAct(kind))
export const reset = () =>
  guarded('Reset', async () => {
    await api.reset()
    byId.clear()
    rewinding.value = null
    agentRun.value = null
    board.value = EMPTY_BOARD
  })

/** Start a task card; spinner follows SSE `agent` events for that run. */
export async function runCard(n: number) {
  if (agentRunning.value) return
  if (!agentReady.value) {
    say('Agent is not ready (set XAI_API_KEY or STRGZ_USE_GROK_CLI=1)', 'error')
    return
  }
  try {
    const started = await api.runAgent({ card: n })
    agentRun.value = {
      run: started.run,
      state: 'started',
      card: started.card,
      text: started.text,
    }
  } catch (e) {
    say(`Couldn’t start task ${n}: ${(e as Error).message}`, 'error')
  }
}
