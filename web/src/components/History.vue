<script setup lang="ts">
// The history list (references/design.md, Components): newest at the top, one sentence per change on a
// vertical spine. "Undo back to here" darkens the spine down to that row and strikes through what it undoes.
import { computed, ref } from 'vue'
import type { Action } from '../api'
import { actions, now, rewindable, rewinding, rewindTo } from '../timeline'
import { CLASS_WORD, describe, glyphOf, statusWord } from '../describe'
import ServiceGlyph from './ServiceGlyph.vue'

defineProps<{ busyIds: Set<number> }>()
const emit = defineEmits<{ confirm: [id: number, approve: boolean]; conflict: [id: number] }>()

const rows = computed(() => actions.value.map((a, i) => ({ a, i })).reverse())
const hover = ref<number | null>(null)
const open = ref<number | null>(null)

const undoCount = (i: number) => actions.value.slice(i).filter(rewindable).length
const shaded = (i: number) => hover.value !== null && i >= hover.value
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
    default:
      return 'muted'
  }
}
/** The chip word; null for a plain "done" row, which shows only its undo-class dot. */
function chip(a: Action): string | null {
  if (a.status === 'undone') return 'Undone'
  return statusWord(a, now.value)
}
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
// The drag handle: pull it down the spine to pick how far back to undo, release to undo.
const listEl = ref<HTMLElement | null>(null)
const dragY = ref<number | null>(null) // handle centre in px from the list top, while dragging or keyed
const REST = 18 // handle centre at rest, above the newest row
const canDrag = computed(() => !rewinding.value && actions.value.some(rewindable))

function centres(): number[] {
  const list = listEl.value
  if (!list) return []
  const top = list.getBoundingClientRect().top
  return [...list.querySelectorAll<HTMLElement>('.row .node')].map((n) => {
    const r = n.getBoundingClientRect()
    return r.top + r.height / 2 - top
  })
}
/** How many rows (from the top) the handle has passed. */
const passed = computed(() => {
  if (dragY.value === null) return 0
  return centres().filter((c) => c <= dragY.value! + 6).length
})
const pickedIndex = computed(() => (passed.value ? rows.value[passed.value - 1].i : null))
const pickedCount = computed(() => (pickedIndex.value === null ? 0 : undoCount(pickedIndex.value)))
const dragLabel = computed(() =>
  pickedCount.value ? `Undo ${pickedCount.value} ${pickedCount.value === 1 ? 'change' : 'changes'}` : 'Drag down to undo',
)

function setY(clientY: number) {
  const list = listEl.value
  if (!list) return
  const c = centres()
  const max = c.length ? c[c.length - 1] : REST
  dragY.value = Math.max(REST, Math.min(max, clientY - list.getBoundingClientRect().top))
  hover.value = pickedIndex.value !== null && pickedCount.value ? pickedIndex.value : null
}
function release() {
  const i = pickedIndex.value
  const n = pickedCount.value
  dragY.value = null
  hover.value = null
  if (i !== null && n) undoFrom(i)
}
let dragging = false
function onDown(e: PointerEvent) {
  if (!canDrag.value) return
  dragging = true
  try {
    ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
  } catch {
    // no active pointer with that id (synthetic events); dragging still works while over the handle
  }
  setY(e.clientY)
}
function onMove(e: PointerEvent) {
  if (dragging) setY(e.clientY)
}
function onUp() {
  if (!dragging) return
  dragging = false
  release()
}
function onCancel() {
  dragging = false
  dragY.value = null
  hover.value = null
}
function step(k: number) {
  const c = centres()
  const list = listEl.value
  if (!list) return
  const next = Math.max(0, Math.min(c.length, passed.value + k))
  setY((next ? c[next - 1] : REST) + list.getBoundingClientRect().top)
}
function onKeydown(e: KeyboardEvent) {
  if (!canDrag.value) return
  if (e.key === 'ArrowDown' || e.key === 'ArrowRight') step(1)
  else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') step(-1)
  else if (e.key === 'End') step(rows.value.length)
  else if (e.key === 'Home') step(-rows.value.length)
  else if (e.key === 'Enter' || e.key === ' ') release()
  else if (e.key === 'Escape') onCancel()
  else return
  e.preventDefault()
  e.stopPropagation()
}

function leave(e: FocusEvent) {
  const to = e.relatedTarget as Node | null
  if (!to || !(e.currentTarget as HTMLElement).contains(to)) hover.value = null
}
</script>

<template>
  <section class="history" aria-label="What Grok changed">
    <div v-if="rows.length" ref="listEl" class="track" :class="{ dragging: dragY !== null }">
      <div v-if="dragY !== null" class="fill" :style="{ height: `${dragY - REST}px` }" aria-hidden="true" />
      <div
        v-if="canDrag"
        class="handle"
        :style="{ top: `${dragY ?? REST}px` }"
        role="slider"
        tabindex="0"
        aria-label="Drag back to undo"
        aria-orientation="vertical"
        :aria-valuemin="0"
        :aria-valuemax="rows.length"
        :aria-valuenow="passed"
        :aria-valuetext="pickedCount ? dragLabel : 'Nothing selected'"
        aria-keyshortcuts="ArrowDown ArrowUp Enter Escape"
        @pointerdown="onDown"
        @pointermove="onMove"
        @pointerup="onUp"
        @pointercancel="onCancel"
        @keydown="onKeydown"
        @blur="dragging || onCancel()"
      >
        <span class="knob" aria-hidden="true"><span /><span /></span>
        <span v-if="dragY === null" class="tip" aria-hidden="true">Now</span>
      </div>
      <span v-if="dragY !== null" class="drag-tip" :style="{ top: `${dragY}px` }" aria-hidden="true">
        <ServiceGlyph service="undo" />{{ dragLabel }}
      </span>
    <ol class="list">
      <li
        v-for="{ a, i } in rows"
        :key="a.id"
        class="row"
        :class="[
          a.status,
          { off: OFF.has(a.status), shaded: shaded(i), edge: hover === i, busy: busyIds.has(a.id) },
        ]"
      >
        <div class="line">
          <span class="node" :style="{ '--f': holdFrac(a) }" aria-hidden="true">
            <span v-if="a.status === 'undoing'" class="spinner" />
            <ServiceGlyph v-else :service="glyphOf(a)" />
          </span>
          <button
            type="button"
            class="what"
            :aria-expanded="open === a.id"
            :aria-controls="`d-${a.id}`"
            @click="open = open === a.id ? null : a.id"
          >
            <span class="sentence">{{ describe(a) }}</span>
            <span class="time">{{ hhmm(a.ts) }}</span>
          </button>
          <span class="status">
            <span v-if="chip(a)" class="chip" :class="tone(a)">
              <ServiceGlyph v-if="a.status === 'undone' && a.verify?.ok" service="check" />
              {{ chip(a) }}<span v-if="a.status === 'undone' && a.verify?.ok" class="sr-only"> and checked</span>
            </span>
            <span v-else class="cls" :class="`c-${a.colour}`">
              <span class="dot" aria-hidden="true" />
              <span class="cls-word">{{ CLASS_WORD[a.colour] }}</span>
            </span>
          </span>
          <span
            class="acts"
            @mouseenter="undoCount(i) && (hover = i)"
            @mouseleave="hover = null"
            @focusin="undoCount(i) && (hover = i)"
            @focusout="leave"
          >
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
              :title="`Undo back to here`"
              @click="undoFrom(i)"
            >
              <ServiceGlyph service="undo" />
              <span v-if="undoCount(i) > 1" class="n">{{ undoCount(i) }}</span>
            </button>
          </span>
        </div>
        <Transition name="details">
          <dl v-if="open === a.id" :id="`d-${a.id}`" class="details">
            <div><dt>Undo</dt><dd>{{ a.undo?.label ?? 'No undo known for this' }}</dd></div>
            <div v-if="a.note"><dt>Note</dt><dd>{{ a.note }}</dd></div>
            <div v-if="check(a)"><dt>Check</dt><dd>{{ check(a) }}</dd></div>
            <div><dt>Called</dt><dd><code>{{ a.tool }}</code> · {{ a.agent }}</dd></div>
          </dl>
        </Transition>
      </li>
    </ol>
    </div>
    <div v-else class="empty">
      <span class="empty-mark" aria-hidden="true"><ServiceGlyph service="undo" /></span>
      <p class="empty-title">Nothing to undo yet</p>
      <p class="empty-body">Run a task. Every change Grok makes lands here.</p>
    </div>
  </section>
</template>

<style scoped>
.track {
  position: relative;
  padding-top: 2.25rem;
}
.list {
  list-style: none;
  margin: 0;
  padding: 0;
}
/* the spine: one line from "now" through every change, oldest at the bottom */
.track::before {
  content: '';
  position: absolute;
  left: calc(var(--node) / 2);
  top: 18px;
  bottom: 2rem;
  width: 1px;
  background: var(--line-strong);
}

/* the drag handle: pull it down the spine, release to undo */
.fill {
  position: absolute;
  z-index: 0;
  left: calc(var(--node) / 2 - 1px);
  top: 18px;
  width: 3px;
  border-radius: 3px;
  background: var(--text);
}
.handle {
  position: absolute;
  z-index: 3;
  left: calc(var(--node) / 2);
  width: 1.75rem;
  height: 1.75rem;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  cursor: grab;
  touch-action: none;
  user-select: none;
  transition: top 260ms var(--ease);
}
.dragging .handle {
  cursor: grabbing;
  transition: none;
}
.knob {
  display: grid;
  place-content: center;
  gap: 3px;
  width: 100%;
  height: 100%;
  background: var(--primary);
  border: 3px solid var(--surface);
  border-radius: 50%;
  box-shadow: 0 0 0 1px var(--primary);
  transition: transform var(--dur) var(--ease);
}
.knob span {
  width: 0.6rem;
  height: 1.5px;
  border-radius: 1px;
  background: var(--on-primary);
}
.handle:hover .knob,
.dragging .knob {
  transform: scale(1.12);
}
.tip {
  position: absolute;
  left: calc(100% + 0.6rem);
  top: 50%;
  transform: translateY(-50%);
  font-size: 0.8125rem;
  font-weight: 500;
  white-space: nowrap;
  color: var(--text-2);
  pointer-events: none;
}
.drag-tip {
  --glyph: 0.875rem;
  position: absolute;
  z-index: 4;
  right: 0;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  height: 2rem;
  padding: 0 0.9rem;
  font-size: 0.875rem;
  font-weight: 500;
  white-space: nowrap;
  color: var(--on-primary);
  background: var(--primary);
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow);
  transform: translateY(-50%);
  pointer-events: none;
  font-variant-numeric: tabular-nums;
}
.row {
  position: relative;
  animation: slide-in 200ms var(--ease) both;
}
@keyframes slide-in {
  from {
    opacity: 0;
    transform: translateY(-8px);
  }
}
.line {
  position: relative;
  display: grid;
  grid-template-columns: var(--node) minmax(0, 1fr) auto minmax(5.5rem, auto);
  align-items: center;
  gap: 1rem;
  min-height: 4rem;
  padding: 0.5rem 0;
}
/* "undo back to here" preview: the spine turns black from the top down to the hovered row */
.shaded .line::before {
  content: '';
  position: absolute;
  left: calc(var(--node) / 2 - 1px);
  top: 0;
  bottom: 0;
  width: 3px;
  border-radius: 3px;
  background: var(--text);
}
.shaded:first-child .line::before {
  top: 50%;
}
.edge .line::before {
  bottom: 50%;
}
.shaded:first-child.edge .line::before {
  display: none;
}

.node {
  --glyph: 1rem;
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: var(--node);
  height: var(--node);
  color: var(--text);
  background: var(--surface);
  border: 1.5px solid var(--text);
  border-radius: 50%;
  transition:
    border-color var(--dur) var(--ease),
    color var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.node > * {
  position: relative;
  z-index: 1;
}
.off .node,
.shaded .node {
  color: var(--text-2);
  border: 1.5px dashed var(--line-strong);
}
.shaded .node {
  transform: scale(0.9);
}
.undoing .node {
  border-color: var(--line-strong);
}
.pending .node {
  border-color: var(--amber);
  color: var(--amber);
}
.conflict .node,
.failed .node {
  border-color: var(--red);
  color: var(--red);
}
/* held: the ring around the node drains as the send time comes closer */
.held .node {
  border: 0;
  background: conic-gradient(var(--amber) calc(var(--f) * 1turn), var(--line) 0);
}
.held .node::after {
  content: '';
  position: absolute;
  inset: 2px;
  border-radius: 50%;
  background: var(--surface);
}

.what {
  display: grid;
  gap: 0.1rem;
  min-width: 0;
  padding: 0.25rem 0;
  text-align: left;
  background: none;
  border: 0;
  border-radius: 6px;
  cursor: pointer;
}
.sentence {
  min-width: 0;
  font-size: 1.0625rem;
  line-height: 1.35;
  overflow-wrap: anywhere;
  transition: color var(--dur) var(--ease);
}
.time {
  font-size: 0.8125rem;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
}
.off .sentence,
.shaded .sentence {
  color: var(--text-2);
  text-decoration: line-through;
  text-decoration-thickness: 1px;
}
.undoing .sentence {
  color: var(--text-2);
}

.status {
  --glyph: 0.875rem;
  display: inline-flex;
  justify-content: flex-end;
}
.cls {
  display: inline-flex;
  flex-direction: row-reverse;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.8125rem;
  font-weight: 500;
  white-space: nowrap;
}
.cls-word {
  opacity: 0;
  transform: translateX(4px);
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.row:hover .cls-word,
.row:focus-within .cls-word {
  opacity: 1;
  transform: none;
}

.acts {
  --glyph: 1rem;
  display: inline-flex;
  justify-content: flex-end;
  gap: 0.4rem;
}
.undo {
  min-width: 2rem;
  padding: 0 0.6rem;
  opacity: 0;
  transition:
    opacity var(--dur) var(--ease),
    background var(--dur) var(--ease),
    color var(--dur) var(--ease);
}
.row:hover .undo,
.row:focus-within .undo {
  opacity: 1;
}
.undo:hover:not(:disabled) {
  color: var(--on-primary);
  background: var(--primary);
  border-color: var(--primary);
}
.n {
  font-variant-numeric: tabular-nums;
}

.details {
  display: grid;
  gap: 0.4rem;
  margin: 0 0 0.75rem calc(var(--node) + 1rem);
  padding: 0.85rem 1rem;
  font-size: 0.875rem;
  background: var(--surface-2);
  border-radius: var(--radius-inner);
}
.details div {
  display: grid;
  grid-template-columns: 4.5rem minmax(0, 1fr);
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
.details-enter-active,
.details-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.details-enter-from,
.details-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

.empty {
  display: grid;
  justify-items: center;
  padding: 4rem 1.5rem;
  text-align: center;
}
.empty-mark {
  --glyph: 1.75rem;
  display: grid;
  place-items: center;
  width: 4.5rem;
  height: 4.5rem;
  margin-bottom: 1.25rem;
  color: var(--text-2);
  border: 1.5px dashed var(--line-strong);
  border-radius: 50%;
}
.empty-title {
  margin: 0;
  font-size: 1.375rem;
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

@media (max-width: 640px) {
  .line {
    grid-template-columns: var(--node) minmax(0, 1fr) auto;
    grid-template-areas:
      'n what what'
      '. status acts';
    row-gap: 0.25rem;
    column-gap: 0.75rem;
  }
  .node {
    grid-area: n;
    align-self: start;
  }
  .what {
    grid-area: what;
  }
  .status {
    grid-area: status;
    justify-content: flex-start;
  }
  .acts {
    grid-area: acts;
  }
  .cls-word,
  .undo {
    opacity: 1;
    transform: none;
  }
  .details {
    margin-left: 0;
  }
  .details div {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>
