<script setup lang="ts">
// The history list (references/design.md, Components): newest at the top, one sentence per change,
// a status word, and "Undo back to here" on hover or focus, which undoes this change and every newer one.
import { computed, ref } from 'vue'
import type { Action } from '../api'
import { actions, now, rewindable, rewinding, rewindTo } from '../timeline'
import { CLASS_WORD, describe, glyphOf, statusWord } from '../describe'
import ServiceGlyph from './ServiceGlyph.vue'

defineProps<{ busyIds: Set<number> }>()
const emit = defineEmits<{ confirm: [id: number, approve: boolean]; conflict: [id: number] }>()

const rows = computed(() =>
  actions.value.map((a, i) => ({ a, i })).reverse(),
)
const hover = ref<number | null>(null)
const open = ref<number | null>(null)

const undoCount = (i: number) => actions.value.slice(i).filter(rewindable).length
const shaded = (i: number, a: Action) => hover.value !== null && i >= hover.value && rewindable(a)
const toIdFor = (i: number) => (i === 0 ? 0 : actions.value[i - 1].id)

function undoFrom(i: number) {
  if (rewinding.value) return
  hover.value = null
  rewindTo(toIdFor(i))
}

const OFF = new Set(['undone', 'compensated', 'blocked'])
function tone(a: Action): string {
  switch (a.status) {
    case 'held':
    case 'pending':
      return 'amber'
    case 'undone':
      return 'green'
    case 'compensated':
    case 'conflict':
    case 'failed':
      return 'red'
    case 'blocked':
    case 'undoing':
      return 'muted'
    default:
      return a.colour
  }
}
const word = (a: Action) => statusWord(a, now.value) ?? CLASS_WORD[a.colour]
const hhmm = (iso: string) =>
  new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', hour12: false })
function holdFrac(a: Action) {
  if (a.status !== 'held' || !a.hold_until) return 0
  const total = Date.parse(a.hold_until) - Date.parse(a.ts)
  return total > 0 ? Math.max(0, Math.min(1, (Date.parse(a.hold_until) - now.value) / total)) : 0
}
function check(a: Action) {
  if (!a.verify) return null
  return a.verify.ok ? 'Re-read the app: it matches' : a.verify.diff ?? 'Re-read the app: it doesn’t match'
}
function leave(e: FocusEvent) {
  const to = e.relatedTarget as Node | null
  if (!to || !(e.currentTarget as HTMLElement).contains(to)) hover.value = null
}
</script>

<template>
  <section class="history" aria-label="What Grok changed">
    <ol v-if="rows.length" class="list">
      <li
        v-for="{ a, i } in rows"
        :key="a.id"
        class="row"
        :class="[a.status, { off: OFF.has(a.status), shaded: shaded(i, a), busy: busyIds.has(a.id) }]"
        @mouseenter="undoCount(i) && (hover = i)"
        @mouseleave="hover = null"
        @focusin="undoCount(i) && (hover = i)"
        @focusout="leave"
      >
        <div class="line">
          <span class="glyph" aria-hidden="true"><ServiceGlyph :service="glyphOf(a)" /></span>
          <button
            type="button"
            class="what"
            :aria-expanded="open === a.id"
            :aria-controls="`d-${a.id}`"
            @click="open = open === a.id ? null : a.id"
          >
            <span class="sentence">{{ describe(a) }}</span>
          </button>
          <span class="time">{{ hhmm(a.ts) }}</span>
          <span class="status" :class="tone(a)">
            <span v-if="a.status === 'undoing'" class="spinner" aria-hidden="true" />
            <span v-else class="pip" aria-hidden="true" />
            {{ word(a) }}
          </span>
          <span class="acts">
            <template v-if="a.status === 'pending'">
              <button type="button" class="btn small primary" :disabled="busyIds.has(a.id)" @click="emit('confirm', a.id, true)">Allow</button>
              <button type="button" class="btn small" :disabled="busyIds.has(a.id)" @click="emit('confirm', a.id, false)">Block</button>
            </template>
            <button v-else-if="a.status === 'conflict'" type="button" class="btn small" @click="emit('conflict', a.id)">Resolve</button>
            <button v-else-if="a.status === 'failed'" type="button" class="btn small" @click="undoFrom(i)">Try again</button>
            <button
              v-else-if="undoCount(i) && !rewinding"
              type="button"
              class="btn small undo"
              :aria-label="`Undo back to here: ${undoCount(i)} ${undoCount(i) === 1 ? 'change' : 'changes'}`"
              @click="undoFrom(i)"
            >
              Undo {{ undoCount(i) === 1 ? '' : `${undoCount(i)} changes` }}
            </button>
          </span>
        </div>
        <div v-if="a.status === 'held'" class="drain" :style="{ '--f': holdFrac(a) }" aria-hidden="true" />
        <dl v-if="open === a.id" :id="`d-${a.id}`" class="details">
          <div><dt>How undo works</dt><dd>{{ a.undo?.label ?? 'No undo known for this' }}</dd></div>
          <div v-if="a.note"><dt>Note</dt><dd>{{ a.note }}</dd></div>
          <div v-if="check(a)"><dt>Check</dt><dd>{{ check(a) }}</dd></div>
          <div><dt>Called</dt><dd><code>{{ a.tool }}</code> by {{ a.agent }}</dd></div>
        </dl>
      </li>
    </ol>
    <div v-else class="empty">
      <p class="empty-title">Nothing to undo yet</p>
      <p class="empty-body">Run a task, and every change Grok makes shows up here.</p>
    </div>
  </section>
</template>

<style scoped>
.history {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-card);
  overflow: hidden;
}
.list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.row {
  position: relative;
  border-top: 1px solid var(--line);
  transition: background var(--dur) var(--ease);
  animation: slide-in 200ms var(--ease) both;
}
.row:first-child {
  border-top: 0;
}
@keyframes slide-in {
  from {
    opacity: 0;
    transform: translateY(-6px);
  }
}
.line {
  display: grid;
  grid-template-columns: 1.5rem minmax(0, 1fr) 3rem 12rem 9.5rem;
  align-items: center;
  gap: 0.75rem;
  min-height: 3.5rem;
  padding: 0.5rem 1rem;
}
.glyph {
  display: inline-flex;
  color: var(--text-2);
}
.what {
  display: block;
  min-width: 0;
  padding: 0.25rem 0;
  text-align: left;
  background: none;
  border: 0;
  border-radius: 4px;
  cursor: pointer;
}
.sentence {
  min-width: 0;
  font-size: 1.0625rem;
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.time {
  justify-self: end;
  font-size: 0.8125rem;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
}
.status {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.875rem;
  font-weight: 500;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.pip {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: currentColor;
}
.status.green {
  color: var(--green);
}
.status.amber {
  color: var(--amber);
}
.status.red {
  color: var(--red);
}
.status.muted {
  color: var(--text-2);
}
.held .status,
.pending .status {
  padding: 0.2rem 0.6rem;
  background: var(--amber-bg);
  border-radius: var(--radius-pill);
}
.acts {
  display: inline-flex;
  justify-content: flex-end;
  gap: 0.4rem;
  min-width: 0;
}
.status {
  justify-self: start;
}
.undo {
  opacity: 0;
  transition: opacity var(--dur) var(--ease);
}
.row:hover .undo,
.row:focus-within .undo {
  opacity: 1;
}

/* the person is needed: a left edge, not a fill */
.pending::before,
.conflict::before,
.failed::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--amber);
}
.conflict::before,
.failed::before {
  background: var(--red);
}

/* undone rows stay: they are the proof */
.off .sentence {
  color: var(--text-2);
  text-decoration: line-through;
  text-decoration-color: currentColor;
}
.off .glyph {
  opacity: 0.6;
}
.undoing .sentence {
  color: var(--text-2);
}
.shaded {
  background: var(--red-bg);
}
.shaded .sentence {
  text-decoration: line-through;
  text-decoration-color: var(--red);
}

.drain {
  position: absolute;
  left: 0;
  bottom: 0;
  height: 2px;
  width: calc(var(--f) * 100%);
  background: var(--amber);
  transition: width 250ms linear;
}

.details {
  display: grid;
  gap: 0.35rem;
  margin: 0;
  padding: 0 1rem 0.9rem 3.25rem;
  font-size: 0.875rem;
}
.details div {
  display: grid;
  grid-template-columns: 8.5rem minmax(0, 1fr);
  gap: 0.75rem;
}
.details dt {
  color: var(--text-2);
}
.details dd {
  margin: 0;
  overflow-wrap: anywhere;
}
.details code {
  font-family: var(--font-mono);
  font-size: 0.8125rem;
}

.empty {
  padding: 3rem 1.5rem;
  text-align: center;
}
.empty-title {
  margin: 0;
  font-size: 1.0625rem;
  font-weight: 500;
}
.empty-body {
  margin: 0.35rem 0 0;
  color: var(--text-2);
}

:root.stage .time,
:root.stage .details {
  display: none;
}
:root.stage .line {
  grid-template-columns: 1.5rem minmax(0, 1fr) 12rem 9.5rem;
}

@media (max-width: 640px) {
  .line {
    grid-template-columns: 1.5rem minmax(0, 1fr) auto;
    grid-template-areas:
      'g what what'
      '. status acts';
    row-gap: 0.35rem;
    padding: 0.75rem;
  }
  .glyph {
    grid-area: g;
  }
  .what {
    grid-area: what;
  }
  .status {
    grid-area: status;
    min-width: 0;
    white-space: normal;
  }
  .acts {
    grid-area: acts;
  }
  .time {
    display: none;
  }
  .details {
    padding-left: 0.75rem;
  }
  .details div {
    grid-template-columns: 1fr;
    gap: 0;
  }
  .undo {
    opacity: 1;
  }
}
</style>
