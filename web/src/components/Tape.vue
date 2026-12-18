<script setup lang="ts">
// The tape. Actions are clips on a track, oldest left. The playhead sits between clips:
// stop k = "the first k actions in effect", stop 0 = before you sat down. Dragging it left
// and letting go rewinds (to_id = actions[k-1].id, or 0). Undone clips drop to the lower lane.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Action } from '../api'
import { actions, now, position, rewindable, rewinding, rewindTo } from '../timeline'
import ServiceGlyph from './ServiceGlyph.vue'

const preview = defineModel<number | null>('preview', { default: null })
defineProps<{ selected: number | null; busyIds: Set<number> }>()
const emit = defineEmits<{ select: [id: number]; confirm: [id: number, approve: boolean] }>()

const scroller = ref<HTMLElement | null>(null)
const reel = ref<HTMLElement | null>(null)
const handle = ref<HTMLElement | null>(null)
const width = ref(1200)
const rem = ref(16)
const dragging = ref(false)
let keyTimer: ReturnType<typeof setTimeout> | undefined
// The handlers' own copy of the preview: a defineModel write is not readable until the parent
// re-renders, so reading preview.value straight after setting it returns the old value.
let draft: number | null = null
function setPreview(v: number | null) {
  draft = v
  preview.value = v
}
let ro: ResizeObserver | undefined

onMounted(() => {
  setPreview(null) // a remount must never leave a preview with no timer to commit it
  rem.value = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16
  ro = new ResizeObserver(([e]) => (width.value = e.contentRect.width))
  if (scroller.value) ro.observe(scroller.value)
})
onBeforeUnmount(() => {
  ro?.disconnect()
  clearTimeout(keyTimer)
})

const n = computed(() => actions.value.length)
const pad = computed(() => 3 * rem.value)
const gap = computed(() => 0.75 * rem.value)
const slot = computed(() => {
  const fit = (width.value - 2 * pad.value) / Math.max(n.value, 5)
  return Math.max(11.5 * rem.value, Math.min(17 * rem.value, fit))
})
const reelWidth = computed(() => Math.max(width.value, 2 * pad.value + n.value * slot.value))
const x = (stop: number) => pad.value + stop * slot.value

const busy = computed(() => rewinding.value !== null)
const stopOf = (toId: number) => (toId === 0 ? 0 : actions.value.findIndex((a) => a.id === toId) + 1)
const handleStop = computed(() => {
  if (rewinding.value) return stopOf(rewinding.value.toId)
  return preview.value ?? position.value
})
const willUndo = computed(() =>
  preview.value === null ? 0 : actions.value.slice(preview.value).filter(rewindable).length,
)

const LOWER = new Set(['undone', 'compensated', 'blocked'])
const lane = (a: Action) => (LOWER.has(a.status) ? 'lower' : 'upper')
const doomed = (i: number, a: Action) => preview.value !== null && i >= preview.value && rewindable(a)

// Slack titles arrive as "Post in C0CTRH2P7MK: …"; the glyph already says Slack.
const short = (t: string) => t.replace(/^Post in [A-Z0-9]{8,}:\s*/, '')
const glyphOf = (a: Action) => (a.tool.startsWith('board_') ? 'board' : String(a.service))
const hhmm = (iso: string) => new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', hour12: false })

function holdLeft(a: Action) {
  if (!a.hold_until) return 0
  return Math.max(0, Date.parse(a.hold_until) - now.value)
}
function holdFrac(a: Action) {
  if (!a.hold_until) return 0
  const total = Date.parse(a.hold_until) - Date.parse(a.ts)
  return total > 0 ? Math.min(1, holdLeft(a) / total) : 0
}
function mss(ms: number) {
  const s = Math.ceil(ms / 1000)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
function stateText(a: Action) {
  switch (a.status) {
    case 'held':
      return `held ${mss(holdLeft(a))}`
    case 'undoing':
      return 'undoing'
    case 'undone':
      return a.verify?.ok ? 'undone · verified' : 'undone'
    case 'compensated':
      return 'corrected'
    case 'blocked':
      return 'blocked'
    case 'conflict':
      return 'changed by someone'
    case 'failed':
      return 'undo failed'
    case 'pending':
      return 'asks first'
    default:
      return ''
  }
}

// Keep the newest clip in view as the agent works.
watch(n, async (len, old) => {
  if (len <= (old ?? 0)) return
  await nextTick()
  scroller.value?.scrollTo({ left: scroller.value.scrollWidth, behavior: 'smooth' })
})

function stopAt(clientX: number) {
  const r = reel.value?.getBoundingClientRect()
  if (!r) return 0
  const s = Math.round((clientX - r.left - pad.value) / slot.value)
  return Math.max(0, Math.min(position.value, s))
}
function onPointerDown(e: PointerEvent) {
  if (busy.value || position.value === 0 || e.button > 0) return
  e.preventDefault()
  ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
  handle.value?.focus({ preventScroll: true })
  dragging.value = true
  setPreview(stopAt(e.clientX))
}
function onPointerMove(e: PointerEvent) {
  if (dragging.value) setPreview(stopAt(e.clientX))
}
function onPointerUp() {
  if (!dragging.value) return
  dragging.value = false
  commit()
}
function onPointerCancel() {
  if (!dragging.value) return
  dragging.value = false
  setPreview(null)
}
function commit() {
  clearTimeout(keyTimer)
  const k = draft
  setPreview(null)
  if (k === null || k >= position.value || busy.value) return
  rewindTo(k === 0 ? 0 : actions.value[k - 1].id)
}
function onKey(e: KeyboardEvent) {
  if (busy.value) return
  const cur = draft ?? position.value
  let next: number | null = null
  if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') next = cur - 1
  else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') next = cur + 1
  else if (e.key === 'Home') next = 0
  else if (e.key === 'End') next = position.value
  else if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault()
    commit()
    return
  } else if (e.key === 'Escape') {
    clearTimeout(keyTimer)
    setPreview(null)
    return
  }
  if (next === null) return
  e.preventDefault()
  next = Math.max(0, Math.min(position.value, next))
  const target = next === position.value ? null : next
  setPreview(target)
  clearTimeout(keyTimer)
  if (target !== null) keyTimer = setTimeout(commit, 900)
}
function onBlur() {
  if (dragging.value) return
  clearTimeout(keyTimer)
  setPreview(null)
}
const ariaText = computed(() => {
  if (busy.value) return 'Rewinding'
  if (preview.value !== null) return `Release to undo ${willUndo.value}`
  return `${actions.value.filter(rewindable).length} in effect`
})
</script>

<template>
  <section class="tape" :class="{ dragging, busy, empty: n === 0 }" aria-label="Agent actions over time">
    <div ref="scroller" class="scroller">
      <div ref="reel" class="reel" :style="{ width: reelWidth + 'px' }">
        <div
          v-for="(a, i) in actions"
          :key="a.id"
          class="clip"
          :class="[
            lane(a),
            a.colour,
            a.status,
            { doomed: doomed(i, a), sel: selected === a.id, busy: busyIds.has(a.id) },
          ]"
          :style="{ left: x(i) + gap / 2 + 'px', width: slot - gap + 'px' }"
        >
          <button class="cover" type="button" :aria-label="`${a.title}, ${a.status}`" @click="emit('select', a.id)" />
          <span class="meta">
            <ServiceGlyph :service="glyphOf(a)" />
            <span class="time mono">{{ hhmm(a.ts) }}</span>
            <span class="pip" aria-hidden="true" />
          </span>
          <span class="title">{{ short(a.title) }}</span>
          <span v-if="a.status === 'pending'" class="ask">
            <button type="button" class="mini yes" @click="emit('confirm', a.id, true)">Allow</button>
            <button type="button" class="mini" @click="emit('confirm', a.id, false)">Block</button>
          </span>
          <span v-else-if="stateText(a)" class="state mono">{{ stateText(a) }}</span>
          <span v-if="a.status === 'held'" class="drain" :style="{ '--f': holdFrac(a) }" />
        </div>

        <div
          class="rail-hit"
          @pointerdown="onPointerDown"
          @pointermove="onPointerMove"
          @pointerup="onPointerUp"
          @pointercancel="onPointerCancel"
          @lostpointercapture="onPointerCancel"
        >
          <div class="rail" :style="{ left: x(0) + 'px', width: n * slot + 'px' }" />
          <div
            v-if="preview !== null && !busy"
            class="cut"
            :style="{ left: x(preview) + 'px', width: (position - preview) * slot + 'px' }"
          />
          <span class="end start mono" :style="{ left: x(0) + 'px' }">sat down</span>
          <span v-if="n" class="end now mono" :style="{ left: x(n) + 'px' }">now</span>
        </div>

        <div class="playhead" :class="{ moving: preview !== null }" :style="{ left: x(handleStop) + 'px' }">
          <div
            ref="handle"
            class="knob"
            role="slider"
            tabindex="0"
            aria-label="Rewind"
            :aria-valuemin="0"
            :aria-valuemax="n"
            :aria-valuenow="handleStop"
            :aria-valuetext="ariaText"
            :aria-disabled="busy || position === 0"
            @pointerdown="onPointerDown"
            @pointermove="onPointerMove"
            @pointerup="onPointerUp"
            @pointercancel="onPointerCancel"
            @keydown="onKey"
            @blur="onBlur"
          >
            <span v-if="willUndo" class="bubble mono">↶ {{ willUndo }}</span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="n === 0" class="hint">
      <span class="kc">1</span><span class="dash">–</span><span class="kc">6</span>
      <span>run a task</span>
    </div>
  </section>
</template>

<style scoped>
.tape {
  --clip-h: 8.6rem;
  --top: 1.75rem;
  --rail-y: calc(var(--top) + var(--clip-h) + 1.6rem);
  --low-y: calc(var(--rail-y) + 2.2rem);
  position: relative;
  min-height: 0;
  display: flex;
  align-items: center;
}
.scroller {
  width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: none;
}
.scroller::-webkit-scrollbar {
  display: none;
}
.reel {
  position: relative;
  height: calc(var(--low-y) + 4.6rem);
}

/* ---- clips ---- */
.clip {
  position: absolute;
  top: var(--top);
  height: var(--clip-h);
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding: 0.75rem 0.85rem 0.8rem;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-card);
  overflow: hidden;
  transition:
    top 260ms var(--ease),
    height 260ms var(--ease),
    opacity 260ms var(--ease),
    border-color var(--dur) var(--ease),
    background var(--dur) var(--ease),
    transform 260ms var(--ease);
  animation: drop-in 320ms var(--ease) both;
}
@keyframes drop-in {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
}
.cover {
  position: absolute;
  inset: 0;
  z-index: 1;
  border: 0;
  background: transparent;
  cursor: pointer;
  border-radius: inherit;
}
.cover:focus-visible {
  outline-offset: -2px;
}
.clip:hover {
  border-color: var(--line-strong);
}
.clip.sel {
  border-color: rgba(237, 237, 237, 0.55);
}
.meta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--text-2);
}
.time {
  font-size: 0.72rem;
  color: var(--text-2);
}
.pip {
  margin-left: auto;
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: var(--c);
  box-shadow: 0 0 0 3px var(--c-soft);
}
.clip.green {
  --c: var(--green);
  --c-soft: var(--green-soft);
}
.clip.amber {
  --c: var(--amber);
  --c-soft: var(--amber-soft);
}
.clip.red {
  --c: var(--red);
  --c-soft: var(--red-soft);
}
.title {
  font-size: 1.05rem;
  line-height: 1.3;
  letter-spacing: -0.01em;
  color: var(--text);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.state {
  margin-top: auto;
  font-size: 0.72rem;
  color: var(--text-2);
}
.ask {
  margin-top: auto;
  display: flex;
  gap: 0.35rem;
  position: relative;
  z-index: 2;
}
.mini {
  font-size: 0.75rem;
  padding: 0.2rem 0.6rem;
  border-radius: var(--radius-pill);
  border: 1px solid var(--line-strong);
  background: transparent;
  cursor: pointer;
}
.mini.yes {
  background: var(--text);
  color: var(--ink);
  border-color: var(--text);
}
.drain {
  position: absolute;
  left: 0;
  bottom: 0;
  height: 2px;
  width: calc(var(--f) * 100%);
  background: var(--c);
  transition: width 250ms linear;
}

/* held: in effect, but nothing has left yet */
.clip.held {
  border-style: dashed;
}
/* waiting for a yes */
.clip.pending {
  border-color: var(--amber);
}
/* someone changed it after the agent: the clip that refuses to come off */
.clip.conflict {
  border-color: var(--red);
  background: linear-gradient(var(--red-soft), var(--red-soft)), var(--surface);
}
.clip.conflict .state,
.clip.failed .state {
  color: var(--red);
}
.clip.undoing {
  animation: pulse 900ms var(--ease) infinite alternate;
}
@keyframes pulse {
  to {
    border-color: rgba(237, 237, 237, 0.6);
  }
}

/* about to be undone while dragging */
.clip.doomed {
  transform: translateY(0.9rem);
  opacity: 0.5;
  border-style: dashed;
  border-color: var(--line-strong);
}

/* peeled off: the lower lane */
.clip.lower {
  top: var(--low-y);
  height: 3.9rem;
  gap: 0.2rem;
  padding: 0.55rem 0.85rem;
  background: transparent;
  border-color: var(--line);
  opacity: 0.85;
}
.clip.lower .title {
  -webkit-line-clamp: 1;
  font-size: 0.85rem;
  text-decoration: line-through;
  text-decoration-color: var(--text-3);
  color: var(--text-2);
}
.clip.lower .meta {
  display: none;
}
.clip.lower .state {
  margin: 0;
}
.clip.compensated .state {
  color: var(--red);
}

/* ---- rail and playhead ---- */
.rail-hit {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(var(--rail-y) - 1.1rem);
  height: 2.2rem;
  cursor: ew-resize;
  touch-action: none;
}
.empty .rail-hit {
  cursor: default;
}
.rail {
  position: absolute;
  top: 50%;
  height: 1px;
  background: var(--line-strong);
}
.cut {
  position: absolute;
  top: calc(50% - 1px);
  height: 3px;
  border-radius: 2px;
  background: var(--red);
  opacity: 0.7;
}
.end {
  position: absolute;
  top: calc(50% + 0.95rem);
  font-size: 0.68rem;
  color: var(--text-2);
  white-space: nowrap;
  pointer-events: none;
}
.end.now {
  transform: translateX(-100%);
}
.playhead {
  position: absolute;
  top: calc(var(--top) - 0.75rem);
  height: calc(var(--rail-y) - var(--top) + 0.75rem);
  width: 0;
  border-left: 2px solid var(--text);
  transform: translateX(-1px);
  transition: left 160ms var(--ease);
  pointer-events: none;
  z-index: 3;
}
.dragging .playhead {
  transition: none;
}
.empty .playhead {
  opacity: 0.35;
}
.knob {
  position: absolute;
  left: -0.8rem;
  bottom: -0.8rem;
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 50%;
  background: var(--text);
  border: 4px solid var(--bg);
  box-shadow: 0 0 0 1px var(--line-strong);
  cursor: grab;
  pointer-events: auto;
  touch-action: none;
}
.dragging .knob {
  cursor: grabbing;
  transform: scale(1.12);
}
.knob[aria-disabled='true'] {
  cursor: default;
}
.bubble {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 0.5rem);
  transform: translateX(-50%);
  padding: 0.15rem 0.5rem;
  font-size: 0.75rem;
  color: var(--ink);
  background: var(--text);
  border-radius: var(--radius-pill);
  white-space: nowrap;
}

/* ---- empty ---- */
.hint {
  position: absolute;
  left: 50%;
  top: calc(var(--top) + var(--clip-h) / 2);
  transform: translate(-50%, -50%);
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--text-2);
  font-size: 0.95rem;
  pointer-events: none;
}
.kc {
  font-family: var(--font-mono);
  font-size: 0.85rem;
  min-width: 1.9rem;
  height: 1.9rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-bottom-width: 2px;
  border-radius: 6px;
}
.dash {
  color: var(--text-3);
}

@media (prefers-reduced-motion: reduce) {
  .clip,
  .playhead {
    transition: none;
    animation: none;
  }
}
</style>
