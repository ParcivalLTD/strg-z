<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import type { BoardState } from '../api'

/** Live second-screen grid for the in-memory demo world (`?world=1`). */

interface WorldEvent {
  id: string
  title: string
  when: string
  guests: string[]
}
interface WorldMessage {
  ts: string
  channel: string
  text: string
}
interface WorldPayment {
  payment_id: string
  amount_eur: number
  customer: string
  status: string
}
interface WorldDraft {
  draft_id: string
  to: string
  subject: string
  body: string
  hold_until?: string | null
}
interface WorldSent {
  message_id: string
  to: string
  subject: string
  body: string
  draft_id?: string
}
interface MailpitSummary {
  ok: boolean
  total: number
  messages: { id: string; from?: string; to: string[]; subject: string; created: string }[]
}
interface WorldState {
  events: WorldEvent[]
  messages: WorldMessage[]
  payments: WorldPayment[]
  drafts: WorldDraft[]
  sent: WorldSent[]
  mailpit: MailpitSummary | null
  hold_seconds: number
}

const EMPTY: WorldState = {
  events: [],
  messages: [],
  payments: [],
  drafts: [],
  sent: [],
  mailpit: null,
  hold_seconds: 120,
}

const world = reactive<WorldState>({ ...EMPTY, events: [], messages: [], payments: [], drafts: [], sent: [] })
const board = reactive<BoardState>({ columns: [], cards: [] })
const conn = ref<'connecting' | 'live' | 'reconnecting' | 'error'>('connecting')
const editing = ref<string | null>(null)
const editBusy = reactive(new Set<string>())
const clock = ref(Date.now())
let clockTimer: ReturnType<typeof setInterval> | undefined
let es: EventSource | null = null
let reconnectTimer: ReturnType<typeof setTimeout> | undefined
let closed = false
let attempt = 0

function apply(snap: WorldState) {
  world.events = snap.events ?? []
  world.messages = snap.messages ?? []
  world.payments = snap.payments ?? []
  world.drafts = snap.drafts ?? []
  world.sent = snap.sent ?? []
  world.mailpit = snap.mailpit ?? null
  world.hold_seconds = snap.hold_seconds ?? 120
}

async function fetchWorld() {
  try {
    const res = await fetch('/api/demo/world')
    if (!res.ok) throw new Error(String(res.status))
    apply((await res.json()) as WorldState)
    return true
  } catch {
    return false
  }
}

function applyBoard(b: BoardState) {
  board.columns = b.columns ?? []
  board.cards = b.cards ?? []
}

async function fetchBoard() {
  try {
    const res = await fetch('/api/board')
    if (res.ok) applyBoard((await res.json()) as BoardState)
  } catch {
    // the board is optional; the other panes keep working without it
  }
}

function parse<T>(e: Event): T | null {
  try {
    return JSON.parse((e as MessageEvent<string>).data) as T
  } catch {
    return null
  }
}

function connectSse() {
  conn.value = attempt === 0 ? 'connecting' : 'reconnecting'
  const src = new EventSource('/api/events')
  es = src
  src.onopen = () => {
    attempt = 0
    conn.value = 'live'
  }
  src.addEventListener('hello', () => {
    attempt = 0
    conn.value = 'live'
    fetchWorld()
    fetchBoard()
  })
  src.addEventListener('board', (e) => {
    const b = parse<BoardState>(e)
    if (b && Array.isArray(b.cards)) applyBoard(b)
  })
  src.addEventListener('world', (e) => {
    const snap = parse<WorldState>(e)
    if (snap) apply(snap)
  })
  src.addEventListener('action', () => {
    // hold_until is stamped on the journal after the tool mutates WORLD; refresh to pick it up
    fetchWorld()
  })
  src.addEventListener('reset', () => {
    apply({ ...EMPTY })
    applyBoard({ columns: [], cards: [] })
    fetchWorld()
    fetchBoard()
  })
  src.onerror = () => {
    src.close()
    if (closed || es !== src) return
    attempt++
    conn.value = 'reconnecting'
    reconnectTimer = setTimeout(connectSse, Math.min(4000, 400 * 2 ** attempt))
  }
}

async function editTitle(ev: WorldEvent) {
  if (editBusy.has(ev.id)) return
  const next = window.prompt('Edit title (as human)', ev.title)
  if (next === null || next.trim() === '' || next === ev.title) return
  editBusy.add(ev.id)
  editing.value = ev.id
  try {
    const res = await fetch(`/api/demo/edit-event/${encodeURIComponent(ev.id)}`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ title: next.trim() }),
    })
    if (!res.ok) throw new Error(String(res.status))
    const updated = (await res.json()) as WorldEvent
    const i = world.events.findIndex((x) => x.id === ev.id)
    if (i >= 0) world.events[i] = { ...world.events[i], ...updated }
  } finally {
    editBusy.delete(ev.id)
    editing.value = null
  }
}

function holdProgress(d: WorldDraft): number | null {
  if (!d.hold_until) return null
  const end = Date.parse(d.hold_until)
  if (Number.isNaN(end)) return null
  const total = Math.max(1, world.hold_seconds) * 1000
  const left = Math.max(0, end - clock.value)
  return Math.min(1, left / total)
}

function holdLabel(d: WorldDraft): string {
  const p = holdProgress(d)
  if (p === null) return 'held'
  const s = Math.max(0, Math.ceil(((d.hold_until ? Date.parse(d.hold_until) : 0) - clock.value) / 1000))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

const paymentsSorted = computed(() =>
  [...world.payments].sort((a, b) => a.payment_id.localeCompare(b.payment_id)),
)
const messagesSorted = computed(() => [...world.messages].sort((a, b) => a.ts.localeCompare(b.ts)))
const eventsSorted = computed(() => [...world.events].sort((a, b) => a.id.localeCompare(b.id)))
const draftsSorted = computed(() => [...world.drafts].sort((a, b) => a.draft_id.localeCompare(b.draft_id)))
const lanes = computed(() =>
  (board.columns.length ? board.columns : ['To do', 'Doing', 'Done']).map((name) => ({
    name,
    cards: board.cards.filter((c) => c.column === name),
  })),
)
const sentSorted = computed(() => [...world.sent].sort((a, b) => a.message_id.localeCompare(b.message_id)))

onMounted(() => {
  clockTimer = setInterval(() => (clock.value = Date.now()), 250)
  fetchWorld().then((ok) => {
    if (!ok) conn.value = 'error'
  })
  fetchBoard()
  connectSse()
})
onBeforeUnmount(() => {
  closed = true
  clearInterval(clockTimer)
  clearTimeout(reconnectTimer)
  es?.close()
})
</script>

<template>
  <div class="world" aria-label="Demo world second screen">
    <header class="top">
      <div class="brand">
        <span class="kbd">Strg</span><span class="kbd">Z</span>
        <span class="title">World</span>
      </div>
      <span class="conn mono" :class="conn">{{ conn }}</span>
    </header>

    <div class="grid">
      <!-- Calendar -->
      <section class="pane calendar">
        <header class="pane-head">
          <span class="app-name">Calendar</span>
          <span class="label">{{ eventsSorted.length }} events</span>
        </header>
        <div class="pane-body">
          <TransitionGroup name="pop" tag="ul" class="list">
            <li v-for="ev in eventsSorted" :key="ev.id" class="card-ev">
              <div class="ev-when mono">{{ ev.when }}</div>
              <div class="ev-title">{{ ev.title }}</div>
              <div v-if="ev.guests?.length" class="guests">
                <span v-for="g in ev.guests" :key="g" class="guest mono">{{ g }}</span>
              </div>
              <button
                type="button"
                class="btn small edit"
                :disabled="editBusy.has(ev.id)"
                @click="editTitle(ev)"
              >
                {{ editing === ev.id ? 'Saving…' : 'Edit title (as human)' }}
              </button>
            </li>
          </TransitionGroup>
          <p v-if="!eventsSorted.length" class="empty">No events yet.</p>
        </div>
      </section>

      <!-- Chat -->
      <section class="pane chat">
        <header class="pane-head">
          <span class="app-name">#team</span>
          <span class="label">Chat</span>
        </header>
        <div class="pane-body feed">
          <TransitionGroup name="pop" tag="ul" class="msgs">
            <li v-for="m in messagesSorted" :key="m.ts" class="msg">
              <div class="msg-meta">
                <span class="bot">strgz-bot</span>
                <span class="mono ch">{{ m.channel }}</span>
              </div>
              <div class="msg-text">{{ m.text }}</div>
            </li>
          </TransitionGroup>
          <p v-if="!messagesSorted.length" class="empty">Channel is quiet.</p>
        </div>
      </section>

      <!-- Payments -->
      <section class="pane payments">
        <header class="pane-head">
          <span class="app-name">Payments</span>
          <span class="label">Ledger</span>
        </header>
        <div class="pane-body">
          <table v-if="paymentsSorted.length" class="ledger">
            <thead>
              <tr>
                <th>Customer</th>
                <th class="num">Amount</th>
                <th>Status</th>
              </tr>
            </thead>
            <TransitionGroup name="pop" tag="tbody">
              <tr v-for="p in paymentsSorted" :key="p.payment_id">
                <td>{{ p.customer }}</td>
                <td class="num mono">€{{ p.amount_eur.toFixed(2) }}</td>
                <td>
                  <span
                    class="pill mono"
                    :class="p.status === 'canceled' ? 'ok' : 'hold'"
                  >{{ p.status }}</span>
                </td>
              </tr>
            </TransitionGroup>
          </table>
          <p v-else class="empty">No payments.</p>
        </div>
      </section>

      <!-- Mail -->
      <section class="pane mail">
        <header class="pane-head">
          <span class="app-name">Mail</span>
          <span class="label">Drafts &amp; Sent</span>
        </header>
        <div class="pane-body">
          <div v-if="draftsSorted.length" class="section">
            <div class="section-label label">Drafts</div>
            <TransitionGroup name="pop" tag="ul" class="list">
              <li v-for="d in draftsSorted" :key="d.draft_id" class="mail-row draft">
                <div class="mail-line">
                  <span class="to mono">{{ d.to }}</span>
                  <span class="subj">{{ d.subject }}</span>
                  <span class="hold mono">{{ holdLabel(d) }}</span>
                </div>
                <div v-if="holdProgress(d) !== null" class="bar" aria-hidden="true">
                  <div class="fill" :style="{ transform: `scaleX(${holdProgress(d)})` }" />
                </div>
              </li>
            </TransitionGroup>
          </div>
          <div v-if="sentSorted.length" class="section">
            <div class="section-label label">Sent</div>
            <TransitionGroup name="pop" tag="ul" class="list">
              <li v-for="m in sentSorted" :key="m.message_id" class="mail-row sent">
                <div class="mail-line">
                  <span class="to mono">{{ m.to }}</span>
                  <span class="subj">{{ m.subject }}</span>
                  <span
                    class="pill mono"
                    :class="m.subject.startsWith('Correction:') ? 'ok' : 'sent'"
                  >{{ m.subject.startsWith('Correction:') ? 'correction' : 'sent' }}</span>
                </div>
              </li>
            </TransitionGroup>
          </div>
          <div v-if="world.mailpit?.ok && world.mailpit.total" class="section mailpit">
            <div class="section-label label">Mailpit · {{ world.mailpit.total }}</div>
            <ul class="list">
              <li v-for="m in world.mailpit.messages.slice(0, 5)" :key="m.id" class="mail-row">
                <div class="mail-line">
                  <span class="to mono">{{ m.to?.[0] || '—' }}</span>
                  <span class="subj">{{ m.subject }}</span>
                </div>
              </li>
            </ul>
          </div>
          <p v-if="!draftsSorted.length && !sentSorted.length" class="empty">Inbox empty.</p>
        </div>
      </section>

      <!-- Board -->
      <section class="pane board">
        <header class="pane-head">
          <span class="app-name">Board</span>
          <span class="label">{{ board.cards.length }} cards</span>
        </header>
        <div class="pane-body lanes">
          <div v-for="lane in lanes" :key="lane.name" class="lane">
            <div class="section-label label">{{ lane.name }} · {{ lane.cards.length }}</div>
            <TransitionGroup name="pop" tag="ul" class="list">
              <li v-for="c in lane.cards" :key="c.card_id" class="card-b">{{ c.title }}</li>
            </TransitionGroup>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.world {
  height: 100%;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  background: var(--bg);
}
.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  height: 52px;
  padding: 0 1.25rem;
  border-bottom: 1px solid var(--line);
  background: var(--bg);
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}
.brand .title {
  margin-left: 0.55rem;
  font-family: var(--font-mono);
  font-size: 0.82rem;
  font-weight: 500;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--text-2);
}
.conn {
  font-size: 0.68rem;
  color: var(--text-3);
}
.conn.live {
  color: var(--green);
}
.conn.reconnecting,
.conn.connecting {
  color: var(--amber);
}
.conn.error {
  color: var(--red);
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr minmax(0, 0.75fr);
  grid-template-rows: 1fr 1fr;
  gap: 1px;
  min-height: 0;
  background: var(--line);
  overflow: hidden;
}

.pane {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  min-height: 0;
  background: var(--surface);
}
.pane-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.7rem 1rem 0.55rem;
  border-bottom: 1px solid var(--line);
  background: var(--bg);
}
.app-name {
  font-size: 0.92rem;
  font-weight: 500;
  letter-spacing: -0.01em;
}
.pane-body {
  min-height: 0;
  overflow: auto;
  padding: 0.75rem 1rem 1rem;
  scrollbar-width: thin;
  scrollbar-color: var(--surface-3) transparent;
}
.feed {
  display: flex;
  flex-direction: column;
}

.list,
.msgs {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  position: relative;
}

.card-ev {
  padding: 0.7rem 0.8rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-inner);
  background: var(--surface-2);
  box-shadow: none;
  display: grid;
  gap: 0.35rem;
}
.ev-when {
  font-size: 0.7rem;
  color: var(--text-3);
}
.ev-title {
  font-size: 0.95rem;
  font-weight: 550;
}
.guests {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}
.guest {
  font-size: 0.66rem;
  padding: 0.12rem 0.4rem;
  color: var(--text-2);
  background: var(--amber-soft);
  border: 1px solid color-mix(in srgb, var(--amber) 40%, transparent);
  border-radius: var(--radius-pill);
}
.edit {
  justify-self: start;
  margin-top: 0.25rem;
  border-radius: var(--radius-pill);
}

.msg {
  padding: 0.55rem 0.7rem;
  border-radius: var(--radius-inner);
  background: var(--surface-2);
  border: 1px solid var(--line);
  box-shadow: none;
}
.msg-meta {
  display: flex;
  gap: 0.5rem;
  align-items: baseline;
  margin-bottom: 0.2rem;
}
.bot {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text);
}
.ch {
  font-size: 0.66rem;
  color: var(--text-3);
}
.msg-text {
  font-size: 0.88rem;
  color: var(--text-2);
  line-height: 1.4;
}

.ledger {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.82rem;
}
.ledger th {
  text-align: left;
  font-family: var(--font-mono);
  font-size: 0.64rem;
  font-weight: 500;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-3);
  padding: 0 0.5rem 0.45rem;
  border-bottom: 1px solid var(--line);
}
.ledger td {
  padding: 0.55rem 0.5rem;
  border-bottom: 1px solid var(--line);
  vertical-align: middle;
}
.ledger .num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.pill {
  display: inline-flex;
  align-items: center;
  height: 1.35rem;
  padding: 0 0.55rem;
  font-size: 0.66rem;
  border-radius: var(--radius-pill);
  border: 1px solid transparent;
  box-shadow: none;
}
.pill.hold {
  color: var(--amber);
  background: var(--amber-soft);
  border-color: color-mix(in srgb, var(--amber) 40%, transparent);
}
.pill.ok {
  color: var(--green);
  background: var(--green-soft);
  border-color: color-mix(in srgb, var(--green) 40%, transparent);
}
.pill.sent {
  color: var(--text-2);
  background: var(--surface-3);
  border-color: var(--line-strong);
}

.section + .section {
  margin-top: 1rem;
}
.section-label {
  margin-bottom: 0.45rem;
}
.mail-row {
  padding: 0.55rem 0.65rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-inner);
  background: var(--surface-2);
  box-shadow: none;
}
.mail-line {
  display: grid;
  grid-template-columns: minmax(0, 9rem) minmax(0, 1fr) auto;
  gap: 0.55rem;
  align-items: center;
}
.to {
  font-size: 0.68rem;
  color: var(--text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.subj {
  font-size: 0.82rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hold {
  font-size: 0.68rem;
  color: var(--amber);
  font-variant-numeric: tabular-nums;
}
.bar {
  margin-top: 0.4rem;
  height: 3px;
  border-radius: 2px;
  background: var(--line);
  overflow: hidden;
}
.fill {
  height: 100%;
  width: 100%;
  transform-origin: left center;
  background: var(--amber);
  transition: transform 250ms linear;
}

.board {
  grid-column: 3;
  grid-row: 1 / span 2;
}
.lanes {
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}
.lane .section-label {
  margin-bottom: 0.45rem;
}
.card-b {
  padding: 0.6rem 0.75rem;
  font-size: 0.92rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-inner);
  background: var(--surface-2);
}

.empty {
  margin: 1.5rem 0 0;
  font-size: 0.82rem;
  color: var(--text-3);
}

.pop-enter-active,
.pop-leave-active {
  transition:
    opacity 200ms var(--ease),
    transform 200ms var(--ease);
}
.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
.pop-leave-active {
  position: absolute;
}
.pop-move {
  transition: transform 200ms var(--ease);
}

@media (prefers-reduced-motion: reduce) {
  .pop-enter-active,
  .pop-leave-active,
  .pop-move,
  .fill {
    transition: none;
  }
}

@media (max-width: 900px) {
  .grid {
    grid-template-columns: 1fr;
    grid-template-rows: none;
    overflow: auto;
  }
  .pane {
    min-height: 16rem;
  }
  .board {
    grid-column: auto;
    grid-row: auto;
  }
}
</style>
