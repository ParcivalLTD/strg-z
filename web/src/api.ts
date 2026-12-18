// Typed client for the backend contract in docs/api.md.
import { createMockApi } from './mock'

export type Colour = 'green' | 'amber' | 'red'
export type Status =
  | 'held'
  | 'done'
  | 'pending'
  | 'blocked'
  | 'undoing'
  | 'undone'
  | 'compensated'
  | 'conflict'
  | 'failed'
export type Service = 'calendar' | 'gmail' | 'slack' | 'github' | 'stripe' | 'demo' | 'unknown'
export type DemoKind = 'event' | 'post' | 'payment' | 'email' | 'card'
export type ConflictChoice = 'overwrite' | 'keep'

export interface Action {
  id: number
  ts: string
  agent: string
  service: Service | string
  tool: string
  title: string
  args: Record<string, unknown>
  result: Record<string, unknown> | null
  colour: Colour
  status: Status
  undo: { tool: string; label: string } | null
  note: string | null
  verify: { ok: boolean; diff: string | null; expected?: unknown; actual?: unknown } | null
  hold_until: string | null
}

export interface RewindEvent {
  state: 'started' | 'finished'
  to_id: number
}

export interface TaskCard {
  n: number
  title: string
  prompt: string
}

export interface AgentEvent {
  run: number
  state: 'started' | 'step' | 'finished' | 'failed'
  card: number | null
  text?: string
  tool?: string
  ok?: boolean
  reply?: string
  error?: string
}

export interface BoardCard {
  card_id: string
  title: string
  column: string
}

export interface BoardState {
  columns: string[]
  cards: BoardCard[]
}

export type ConnState = 'connecting' | 'live' | 'reconnecting'

export interface StreamHandlers {
  hello(now: string): void
  action(a: Action): void
  reset(): void
  rewind(e: RewindEvent): void
  agent?(e: AgentEvent): void
  board?(b: BoardState): void
  conn(state: ConnState): void
}

export interface VoiceToken {
  url: string
  token: string
  room: string
}

export interface Api {
  readonly mock: boolean
  getActions(): Promise<{ actions: Action[]; now: string }>
  rewind(toId: number): Promise<{ results: Action[] }>
  resolveConflict(id: number, choice: ConflictChoice): Promise<Action>
  confirm(id: number, approve: boolean): Promise<Action>
  demoAct(kind: DemoKind): Promise<unknown>
  reset(): Promise<unknown>
  getAgentCards(): Promise<{ cards: TaskCard[]; ready: boolean }>
  runAgent(body: { card?: number; text?: string; wait?: boolean }): Promise<{
    run: number
    card: number | null
    state: string
    text?: string
  }>
  getBoard(): Promise<BoardState>
  /** Subscribe to `/api/events`. Reconnects by itself; returns an unsubscribe function. */
  subscribe(h: StreamHandlers): () => void
}

export async function fetchVoiceToken(): Promise<VoiceToken> {
  return req('POST', '/api/voice/token')
}

/** True when `/api/health` answers OK. Used by the connection banner; never throws. */
export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch('/api/health', { method: 'GET' })
    return res.ok
  } catch {
    return false
  }
}

async function req<T>(method: 'GET' | 'POST', path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`${method} ${path}: ${res.status} ${text.slice(0, 160)}`.trim())
  }
  const text = await res.text()
  return (text ? JSON.parse(text) : null) as T
}

function parse<T>(e: Event): T | null {
  try {
    return JSON.parse((e as MessageEvent<string>).data) as T
  } catch {
    return null
  }
}

function subscribeSse(h: StreamHandlers): () => void {
  let es: EventSource | null = null
  let timer: ReturnType<typeof setTimeout> | undefined
  let attempt = 0
  let closed = false

  const connect = () => {
    h.conn(attempt === 0 ? 'connecting' : 'reconnecting')
    const src = new EventSource('/api/events')
    es = src
    src.onopen = () => {
      attempt = 0
      h.conn('live')
    }
    src.addEventListener('hello', (e) => {
      attempt = 0
      h.conn('live')
      h.hello(parse<{ now: string }>(e)?.now ?? new Date().toISOString())
    })
    src.addEventListener('action', (e) => {
      const a = parse<Action>(e)
      if (a && typeof a.id === 'number') h.action(a)
    })
    src.addEventListener('reset', () => h.reset())
    src.addEventListener('rewind', (e) => {
      const r = parse<RewindEvent>(e)
      if (r) h.rewind(r)
    })
    src.addEventListener('agent', (e) => {
      const a = parse<AgentEvent>(e)
      if (a && typeof a.run === 'number') h.agent?.(a)
    })
    src.addEventListener('board', (e) => {
      const b = parse<BoardState>(e)
      if (b && Array.isArray(b.cards)) h.board?.(b)
    })
    // Native EventSource retry gives up on HTTP errors (e.g. a 502 from the proxy while
    // the backend restarts), so always reconnect ourselves with a capped backoff.
    src.onerror = () => {
      src.close()
      if (closed || es !== src) return
      attempt++
      h.conn('reconnecting')
      timer = setTimeout(connect, Math.min(4000, 400 * 2 ** attempt))
    }
  }

  connect()
  return () => {
    closed = true
    clearTimeout(timer)
    es?.close()
  }
}

const httpApi: Api = {
  mock: false,
  getActions: () => req('GET', '/api/actions'),
  rewind: (toId) => req('POST', '/api/rewind', { to_id: toId }),
  resolveConflict: (id, choice) => req('POST', `/api/conflict/${id}`, { choice }),
  confirm: (id, approve) => req('POST', `/api/confirm/${id}`, { approve }),
  demoAct: (kind) => req('POST', '/api/demo/act', { kind }),
  reset: () => req('POST', '/api/reset'),
  getAgentCards: () => req('GET', '/api/agent/cards'),
  runAgent: (body) => req('POST', '/api/agent/run', body),
  getBoard: () => req('GET', '/api/board'),
  subscribe: subscribeSse,
}

export const params = new URLSearchParams(location.search)
export const flags = {
  mock: params.get('mock') === '1',
  dev: params.get('dev') === '1',
  stage: params.get('stage') === '1',
}

export const api: Api = flags.mock ? createMockApi() : httpApi
