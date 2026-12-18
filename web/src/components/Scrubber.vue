<script setup lang="ts">
// The slider. Stop k = "the first k actions in effect"; stop 0 = before you sat down.
// Releasing on stop k calls rewind(to_id = actions[k-1].id), or to_id 0 for stop 0.
import { computed, onBeforeUnmount, ref } from 'vue'
import { actions, position, rewindable, rewinding, rewindProgress, rewindTo } from '../timeline'

/** Stop being previewed while dragging (null = not dragging). */
const preview = defineModel<number | null>('preview', { default: null })

const track = ref<HTMLElement | null>(null)
const handle = ref<HTMLElement | null>(null)
const dragging = ref(false)
let keyTimer: ReturnType<typeof setTimeout> | undefined

const n = computed(() => actions.value.length)
const busy = computed(() => rewinding.value !== null)
const stopOf = (toId: number) => (toId === 0 ? 0 : actions.value.findIndex((a) => a.id === toId) + 1)

/** Where the handle sits: rewind target while rewinding, else the drag preview, else the live position. */
const handleStop = computed(() => {
  if (rewinding.value) return stopOf(rewinding.value.toId)
  return preview.value ?? position.value
})
/** Stop of the newest row the running rewind walks (where the progress band starts). */
const rewindFrom = computed(() => {
  const t = rewinding.value?.targets ?? []
  return t.length ? stopOf(Math.max(...t)) : handleStop.value
})

const pct = (stop: number) => (n.value === 0 ? 0 : stop / n.value)
const willUndo = computed(() =>
  preview.value === null ? 0 : actions.value.slice(preview.value).filter(rewindable).length,
)

function stopAt(clientX: number) {
  const el = track.value
  if (!el) return 0
  const r = el.getBoundingClientRect()
  const inset = parseFloat(getComputedStyle(el).getPropertyValue('--inset')) || 0
  const ratio = (clientX - r.left - inset) / Math.max(1, r.width - 2 * inset)
  return Math.max(0, Math.min(position.value, Math.round(ratio * n.value)))
}

function onPointerDown(e: PointerEvent) {
  if (busy.value || position.value === 0 || e.button > 0) return
  e.preventDefault()
  track.value?.setPointerCapture(e.pointerId)
  handle.value?.focus({ preventScroll: true })
  dragging.value = true
  preview.value = stopAt(e.clientX)
}
function onPointerMove(e: PointerEvent) {
  if (!dragging.value) return
  preview.value = stopAt(e.clientX)
}
function onPointerUp(e: PointerEvent) {
  if (!dragging.value) return
  dragging.value = false
  track.value?.releasePointerCapture(e.pointerId)
  commit()
}
// A drag that ends without pointerup (capture lost, window blur) previews nothing and rewinds nothing.
function onPointerCancel() {
  if (!dragging.value) return
  dragging.value = false
  preview.value = null
}

function commit() {
  clearTimeout(keyTimer)
  const k = preview.value
  preview.value = null
  if (k === null || k >= position.value || busy.value) return
  rewindTo(k === 0 ? 0 : actions.value[k - 1].id)
}

function onKey(e: KeyboardEvent) {
  if (busy.value) return
  const cur = preview.value ?? position.value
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
    preview.value = null
    return
  }
  if (next === null) return
  e.preventDefault()
  next = Math.max(0, Math.min(position.value, next))
  preview.value = next === position.value ? null : next
  // Arrow keys rewind on their own once you stop pressing.
  clearTimeout(keyTimer)
  if (preview.value !== null) keyTimer = setTimeout(commit, 900)
}

function onBlur() {
  if (dragging.value) return
  clearTimeout(keyTimer)
  preview.value = null
}

onBeforeUnmount(() => clearTimeout(keyTimer))

const status = computed(() => {
  if (busy.value) {
    const { done, total } = rewindProgress.value
    return `Rewinding ${done} / ${total}`
  }
  if (preview.value !== null) {
    const k = willUndo.value
    return k === 0 ? 'Nothing to undo here' : `Release to undo ${k} action${k === 1 ? '' : 's'}`
  }
  if (n.value === 0) return 'No actions yet'
  const live = actions.value.filter(rewindable).length
  return `${live} of ${n.value} in effect`
})
const progressPct = computed(() => {
  const { done, total } = rewindProgress.value
  return total === 0 ? 0 : done / total
})
</script>

<template>
  <div class="scrubber" :class="{ busy, dragging, previewing: preview !== null }">
    <div class="meta">
      <span class="label">timeline</span>
      <span class="status mono" aria-live="polite">
        <span v-if="busy" class="spinner" />
        {{ status }}
      </span>
      <span class="hints">
        <span class="kbd">←</span><span class="kbd">→</span>
        <span class="hint-text">one stop</span>
        <span class="kbd">Home</span>
        <span class="hint-text">to 0</span>
        <span class="kbd">Ctrl</span><span class="kbd">Z</span>
        <span class="hint-text">undo last</span>
      </span>
    </div>

    <div
      ref="track"
      class="track"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerCancel"
      @lostpointercapture="onPointerCancel"
    >
      <div class="rail" />
      <div class="fill" :style="{ '--p': pct(handleStop) }" />
      <div
        v-if="preview !== null && !busy"
        class="undo-span"
        :style="{ '--a': pct(preview), '--b': pct(position) }"
      />
      <div
        v-if="busy"
        class="rewind-span"
        :style="{ '--a': pct(handleStop), '--b': pct(Math.max(rewindFrom, handleStop)), '--q': progressPct }"
      >
        <div class="rewind-fill" />
      </div>

      <div class="tick origin" :class="{ on: handleStop === 0 }" :style="{ '--p': 0 }" title="before you sat down" />
      <div
        v-for="(a, i) in actions"
        :key="a.id"
        class="tick"
        :class="[
          'c-' + a.colour,
          {
            off: !rewindable(a) && a.status !== 'undoing',
            doomed: preview !== null && i >= preview && rewindable(a),
          },
        ]"
        :style="{ '--p': pct(i + 1) }"
        :title="a.title"
      />

      <div
        ref="handle"
        class="handle"
        role="slider"
        tabindex="0"
        aria-label="Rewind the world"
        :aria-valuemin="0"
        :aria-valuemax="n"
        :aria-valuenow="handleStop"
        :aria-valuetext="status"
        :aria-disabled="busy || position === 0"
        :style="{ '--p': pct(handleStop) }"
        @keydown="onKey"
        @blur="onBlur"
      >
        <span class="grip" />
        <span v-if="preview !== null && willUndo > 0" class="bubble mono">↶ {{ willUndo }}</span>
      </div>
    </div>

    <div class="ends">
      <span class="end-label">before you sat down</span>
      <span class="end-label">now</span>
    </div>
  </div>
</template>

<style scoped>
.scrubber {
  --inset: 18px;
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.75rem 1.5rem 0.9rem;
  user-select: none;
}
.meta {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 0.4rem;
}
.status {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8rem;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}
.previewing .status {
  color: var(--text);
}
.hints {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
}
.hint-text {
  margin: 0 0.75rem 0 0.3rem;
  font-size: 0.74rem;
  color: var(--text-3);
}
.hint-text:last-child {
  margin-right: 0;
}

.track {
  position: relative;
  height: 3.25rem;
  cursor: pointer;
  touch-action: none;
}
.busy .track {
  cursor: progress;
}
/* x position for a fraction --p of the track, inside the inset */
.rail,
.fill,
.undo-span,
.rewind-span {
  position: absolute;
  top: 50%;
  height: 2px;
  transform: translateY(-50%);
  border-radius: 2px;
}
.rail {
  left: var(--inset);
  right: var(--inset);
  background: var(--line-strong);
}
.fill {
  left: var(--inset);
  width: calc((100% - 2 * var(--inset)) * var(--p));
  background: rgba(237, 237, 237, 0.55);
  transition: width 180ms var(--ease);
}
.dragging .fill {
  transition-duration: 80ms;
}
.undo-span {
  left: calc(var(--inset) + (100% - 2 * var(--inset)) * var(--a));
  width: calc((100% - 2 * var(--inset)) * (var(--b) - var(--a)));
  height: 0;
  background: none;
  border-top: 2px dashed rgba(255, 255, 255, 0.4);
}
.rewind-span {
  left: calc(var(--inset) + (100% - 2 * var(--inset)) * var(--a));
  width: calc((100% - 2 * var(--inset)) * (var(--b) - var(--a)));
  background: rgba(255, 255, 255, 0.12);
  overflow: hidden;
}
.rewind-fill {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: calc(100% * var(--q));
  background: var(--text);
  transition: width 300ms var(--ease);
}

.tick {
  position: absolute;
  top: 50%;
  left: calc(var(--inset) + (100% - 2 * var(--inset)) * var(--p));
  width: 2px;
  height: 0.9rem;
  transform: translate(-50%, -50%);
  border-radius: 1px;
  background: currentColor;
  transition:
    opacity var(--dur) var(--ease),
    height var(--dur) var(--ease);
  pointer-events: none;
}
.tick.off {
  opacity: 0.25;
  height: 0.5rem;
}
.tick.doomed {
  opacity: 0.45;
  height: 0.55rem;
}
.tick.origin {
  width: 0.55rem;
  height: 0.55rem;
  border-radius: 2px;
  background: var(--bg);
  border: 1px solid var(--text-3);
}
.tick.origin.on {
  border-color: var(--text);
}

.handle {
  position: absolute;
  top: 50%;
  left: calc(var(--inset) + (100% - 2 * var(--inset)) * var(--p));
  width: 1.4rem;
  height: 2.3rem;
  transform: translate(-50%, -50%);
  display: grid;
  place-items: center;
  background: var(--text);
  border-radius: 7px;
  box-shadow:
    0 0 0 4px rgba(255, 255, 255, 0.07),
    0 6px 18px rgba(0, 0, 0, 0.6);
  cursor: grab;
  transition:
    left 180ms var(--ease),
    background var(--dur) var(--ease),
    box-shadow var(--dur) var(--ease),
    transform var(--dur) var(--ease);
  outline: none;
}
.handle:focus-visible {
  outline: 2px solid rgba(237, 237, 237, 0.85);
  outline-offset: 3px;
  box-shadow:
    0 0 0 4px rgba(255, 255, 255, 0.22),
    0 6px 18px rgba(0, 0, 0, 0.6);
}
.dragging .handle {
  cursor: grabbing;
  transform: translate(-50%, -50%) scale(1.06);
  box-shadow:
    0 0 0 6px rgba(255, 255, 255, 0.12),
    0 6px 18px rgba(0, 0, 0, 0.6);
  transition-duration: 80ms;
}
.busy .handle,
.handle[aria-disabled='true'] {
  background: #3a3a3a;
  cursor: not-allowed;
}
.busy .handle {
  cursor: progress;
}
.grip {
  width: 6px;
  height: 0.85rem;
  border-left: 1.5px solid rgba(0, 0, 0, 0.45);
  border-right: 1.5px solid rgba(0, 0, 0, 0.45);
}
.bubble {
  position: absolute;
  bottom: calc(100% + 0.45rem);
  left: 50%;
  transform: translateX(-50%);
  padding: 0.1rem 0.45rem;
  font-size: 0.74rem;
  white-space: nowrap;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-radius: 5px;
}

.ends {
  display: flex;
  justify-content: space-between;
  padding: 0 calc(var(--inset) - 0.4rem);
}
.end-label {
  font-family: var(--font-mono);
  font-size: 0.66rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-3);
}

:root.stage .hints {
  display: none;
}
</style>
