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

const liveCount = computed(() => actions.value.filter(rewindable).length)

const statusStrong = computed(() => {
  if (busy.value) {
    const { done, total } = rewindProgress.value
    return `Rewinding ${done} of ${total}…`
  }
  if (preview.value !== null) {
    const k = willUndo.value
    if (k === 0) return 'Nothing to undo here.'
    return `Release to undo ${k} action${k === 1 ? '' : 's'}.`
  }
  if (n.value === 0) return 'No actions yet.'
  return `${liveCount.value} action${liveCount.value === 1 ? '' : 's'} in effect.`
})

const statusMuted = computed(() => {
  if (busy.value) return 'Re-reading each service.'
  if (preview.value !== null) return 'Newest first, verified by re-read.'
  if (n.value === 0) return 'Pick a task card or speak to Mazed.'
  return 'Drag left or press Ctrl+Z to rewind.'
})

const ariaStatus = computed(() => `${statusStrong.value} ${statusMuted.value}`)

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
  clearTimeout(keyTimer)
  if (preview.value !== null) keyTimer = setTimeout(commit, 900)
}

function onBlur() {
  if (dragging.value) return
  clearTimeout(keyTimer)
  preview.value = null
}

onBeforeUnmount(() => clearTimeout(keyTimer))

const progressPct = computed(() => {
  const { done, total } = rewindProgress.value
  return total === 0 ? 0 : done / total
})
</script>

<template>
  <div class="scrubber v-border" :class="{ busy, dragging, previewing: preview !== null }">
    <div class="meta">
      <p class="status" aria-live="polite">
        <span v-if="busy" class="spinner" />
        <strong>{{ statusStrong }}</strong>
        <span class="muted">{{ statusMuted }}</span>
      </p>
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
        :aria-valuetext="ariaStatus"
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
  --inset: 22px;
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.9rem 1.25rem 0.9rem;
  background: var(--surface);
  border-radius: var(--radius-card);
  user-select: none;
  box-shadow: none;
}
.meta {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 0.45rem;
}
.status {
  margin: 0;
  display: inline-flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0.35rem 0.55rem;
  font-size: 0.92rem;
  letter-spacing: -0.01em;
  font-variant-numeric: tabular-nums;
}
.status strong {
  font-weight: 500;
  color: var(--text);
}
.status .muted {
  color: var(--text-2);
}
.hints {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
}
.hint-text {
  margin: 0 0.75rem 0 0.3rem;
  font-size: 0.72rem;
  color: var(--text-3);
}
.hint-text:last-child {
  margin-right: 0;
}

.track {
  position: relative;
  height: 3rem;
  cursor: pointer;
  touch-action: none;
}
.busy .track {
  cursor: progress;
}
.rail,
.fill,
.undo-span,
.rewind-span {
  position: absolute;
  top: 50%;
  height: 3px;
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
  border-top: 2px dashed rgba(237, 237, 237, 0.4);
}
.rewind-span {
  left: calc(var(--inset) + (100% - 2 * var(--inset)) * var(--a));
  width: calc((100% - 2 * var(--inset)) * (var(--b) - var(--a)));
  background: rgba(237, 237, 237, 0.12);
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
  width: 0.5rem;
  height: 0.5rem;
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
  width: 1.15rem;
  height: 2.15rem;
  transform: translate(-50%, -50%);
  display: grid;
  place-items: center;
  background: var(--text);
  border-radius: 6px;
  box-shadow: none;
  cursor: grab;
  transition:
    left 180ms var(--ease),
    background var(--dur) var(--ease),
    transform var(--dur) var(--ease);
  outline: none;
}
.handle:focus-visible {
  outline: 2px solid rgba(237, 237, 237, 0.85);
  outline-offset: 3px;
}
.dragging .handle {
  cursor: grabbing;
  transform: translate(-50%, -50%) scale(1.06);
  transition-duration: 80ms;
}
.busy .handle,
.handle[aria-disabled='true'] {
  background: var(--surface-3);
  border: 1px solid var(--line-strong);
  cursor: not-allowed;
}
.busy .handle {
  cursor: progress;
}
.grip {
  width: 5px;
  height: 0.85rem;
  border-left: 1.5px solid rgba(13, 13, 15, 0.45);
  border-right: 1.5px solid rgba(13, 13, 15, 0.45);
}
.bubble {
  position: absolute;
  bottom: calc(100% + 0.4rem);
  left: 50%;
  transform: translateX(-50%);
  padding: 0.1rem 0.45rem;
  font-size: 0.72rem;
  white-space: nowrap;
  color: var(--ink);
  background: var(--text);
  border-radius: var(--radius-pill);
  box-shadow: none;
}

.ends {
  display: flex;
  justify-content: space-between;
  padding: 0 calc(var(--inset) - 0.4rem);
}
.end-label {
  font-family: var(--font-mono);
  font-size: 0.64rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-3);
}

:root.stage .hints {
  display: none;
}
</style>
