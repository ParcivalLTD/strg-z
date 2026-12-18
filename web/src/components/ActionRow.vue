<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { Action } from '../api'
import { now } from '../timeline'
import ServiceGlyph from './ServiceGlyph.vue'

const props = defineProps<{ action: Action; preview: boolean; busy: boolean }>()
const emit = defineEmits<{ confirm: [approve: boolean]; conflict: [] }>()

const SERVICES: Record<string, string> = {
  calendar: 'Calendar',
  gmail: 'Gmail',
  slack: 'Slack',
  github: 'GitHub',
  stripe: 'Stripe',
  demo: 'Demo',
}
const STATUS: Record<string, string> = {
  held: 'held',
  done: 'done',
  pending: 'needs you',
  blocked: 'blocked',
  undoing: 'undoing',
  undone: 'undone ✓',
  compensated: 'compensated',
  conflict: 'conflict',
  failed: 'failed',
}

const SCRAMBLE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789·+#@'

const a = computed(() => props.action)
const time = computed(() => {
  const d = new Date(a.value.ts)
  return Number.isNaN(d.getTime()) ? '--:--:--' : d.toLocaleTimeString('de-DE', { hour12: false })
})
const serviceLabel = computed(() => SERVICES[a.value.service] ?? a.value.service ?? 'Unknown')
const struck = computed(() => ['undone', 'compensated', 'blocked'].includes(a.value.status))

const countdown = computed(() => {
  if (a.value.status !== 'held' || !a.value.hold_until) return null
  const ms = Date.parse(a.value.hold_until) - now.value
  if (Number.isNaN(ms)) return null
  const s = Math.max(0, Math.ceil(ms / 1000))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
})

const verify = computed(() => {
  const v = a.value.verify
  if (!v) return null
  if (v.ok) return { ok: true, text: '' }
  return { ok: false, text: v.diff || 're-read disagrees' }
})

const statusText = computed(() => {
  if (a.value.status === 'conflict') return 'conflict · resolve'
  return STATUS[a.value.status] ?? a.value.status
})

const displayStatus = ref(statusText.value)
let scrambleTimer: ReturnType<typeof setInterval> | undefined
let scrambleEnd: ReturnType<typeof setTimeout> | undefined

function scrambleTo(target: string) {
  clearInterval(scrambleTimer)
  clearTimeout(scrambleEnd)
  const reduce =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reduce) {
    displayStatus.value = target
    return
  }
  const len = Math.max(target.length, 6)
  const started = performance.now()
  scrambleTimer = setInterval(() => {
    const t = Math.min(1, (performance.now() - started) / 240)
    let out = ''
    for (let i = 0; i < len; i++) {
      if (i < target.length && t > i / len) out += target[i]
      else out += SCRAMBLE[(Math.random() * SCRAMBLE.length) | 0]
    }
    displayStatus.value = out.slice(0, target.length || len)
  }, 24)
  scrambleEnd = setTimeout(() => {
    clearInterval(scrambleTimer)
    displayStatus.value = target
  }, 240)
}

watch(
  () => a.value.status,
  (next, prev) => {
    const target = statusText.value
    if (
      next === 'undoing' ||
      next === 'undone' ||
      next === 'compensated' ||
      prev === 'undoing'
    ) {
      scrambleTo(target)
    } else {
      displayStatus.value = target
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  clearInterval(scrambleTimer)
  clearTimeout(scrambleEnd)
})
</script>

<template>
  <article
    class="row"
    :class="[
      'st-' + a.status,
      'col-' + a.colour,
      { struck, preview: preview && !struck },
    ]"
  >
    <div class="time mono">{{ time }}</div>

    <div class="service">
      <span class="glyph-well">
        <ServiceGlyph :service="a.service" />
      </span>
      <span class="service-name">{{ serviceLabel }}</span>
    </div>

    <div class="main">
      <div class="title-line">
        <span class="title">{{ a.title }}</span>
        <span v-if="preview && !struck" class="will-undo mono">↶ will undo</span>
      </div>
      <div class="sub">
        <span v-if="a.undo" class="undo mono">↶ {{ a.undo.label }}</span>
        <span v-else class="undo none mono">no undo</span>
        <span v-if="a.note" class="note">{{ a.note }}</span>
      </div>
      <div v-if="verify && (struck || a.status === 'failed' || a.status === 'conflict')" class="verify mono" :class="{ bad: !verify.ok }">
        <template v-if="verify.ok">re-read <span class="tick">✓</span> matches</template>
        <template v-else>{{ verify.text }}</template>
      </div>
      <div v-if="a.status === 'pending'" class="decide">
        <button class="btn small primary" :disabled="busy" @click="emit('confirm', true)">Approve</button>
        <button class="btn small danger" :disabled="busy" @click="emit('confirm', false)">Block</button>
      </div>
    </div>

    <div class="klass" :class="'c-' + a.colour">
      <span class="dot" />
      <span class="label">{{ a.colour }}</span>
    </div>

    <div class="status">
      <button
        v-if="a.status === 'conflict'"
        class="badge mono"
        title="Open the conflict"
        @click="emit('conflict')"
      >
        {{ displayStatus }}
      </button>
      <span v-else class="badge mono">
        <span v-if="a.status === 'undoing'" class="spinner" />
        <span v-else-if="a.status === 'done'" class="dot" :class="'c-' + a.colour" />
        {{ displayStatus }}
        <span v-if="countdown" class="countdown">{{ countdown }}</span>
      </span>
    </div>
  </article>
</template>

<style scoped>
.row {
  position: relative;
  display: grid;
  grid-template-columns: 5.2rem 7rem minmax(0, 1fr) 5.2rem 10rem;
  align-items: start;
  column-gap: 1rem;
  padding: 0.7rem 1rem;
  border-bottom: 1px solid var(--line);
  transition:
    opacity var(--dur) var(--ease),
    background var(--dur) var(--ease);
}
.row::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0.55rem;
  bottom: 0.55rem;
  width: 2px;
  border-radius: 1px;
  background: transparent;
  transition: background var(--dur) var(--ease);
}
.row:hover {
  background: rgba(237, 237, 237, 0.02);
}
.time {
  padding-top: 0.35rem;
  font-size: 0.74rem;
  color: var(--text-3);
  font-variant-numeric: tabular-nums;
}
.service {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding-top: 0.05rem;
  font-size: 0.8rem;
  color: var(--text-2);
  min-width: 0;
}
.glyph-well {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  flex: none;
  background: var(--surface-2);
  border-radius: var(--radius-inner);
  border: 1px solid var(--line);
}
.service-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.main {
  min-width: 0;
}
.title-line {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
  min-width: 0;
}
.title {
  font-size: 0.92rem;
  font-weight: 500;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
  text-decoration-line: line-through;
  text-decoration-thickness: 1.5px;
  text-decoration-color: transparent;
  transition:
    text-decoration-color var(--dur) var(--ease),
    color var(--dur) var(--ease);
}
.will-undo {
  flex: none;
  font-size: 0.68rem;
  color: var(--text);
  padding: 0.05rem 0.4rem;
  border: 1px dashed var(--line-strong);
  border-radius: 4px;
}
.sub {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  column-gap: 1rem;
  row-gap: 0.1rem;
  margin-top: 0.15rem;
  min-width: 0;
}
.undo {
  font-size: 0.74rem;
  color: var(--text-2);
}
.undo.none {
  color: var(--text-3);
}
.note {
  font-size: 0.78rem;
  color: var(--text-3);
}
.verify {
  margin-top: 0.25rem;
  font-size: 0.72rem;
  color: var(--text-2);
}
.verify .tick {
  color: var(--green);
}
.verify.bad {
  color: var(--red);
}
.decide {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.5rem;
}
.klass {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding-top: 0.35rem;
}
.klass .label {
  color: inherit;
  opacity: 0.85;
}
.status {
  display: flex;
  justify-content: flex-end;
}
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  min-height: 1.45rem;
  padding: 0 0.55rem;
  font-size: 0.7rem;
  white-space: nowrap;
  color: var(--text);
  background: var(--surface-3);
  border: 1px solid transparent;
  border-radius: var(--radius-pill);
  box-shadow: none;
  transition:
    color var(--dur) var(--ease),
    background var(--dur) var(--ease),
    border-color var(--dur) var(--ease);
}
.countdown {
  font-variant-numeric: tabular-nums;
  color: var(--text);
}

.st-held .badge {
  background: transparent;
  border-color: var(--line-strong);
  color: var(--text-2);
}
.st-pending .badge {
  background: transparent;
  border-color: rgba(251, 44, 54, 0.5);
  color: var(--red);
  animation: pulse 1.6s ease-in-out infinite;
}
.st-pending::before {
  background: var(--red);
}
.st-blocked .badge {
  background: transparent;
  color: var(--text-3);
  text-decoration: line-through;
}
.st-undoing {
  background: rgba(237, 237, 237, 0.02);
}
.st-undoing::before {
  background: var(--text);
}
.st-undoing .badge {
  background: transparent;
  border-color: var(--line-strong);
}
.st-undone .badge,
.st-compensated .badge {
  background: transparent;
  text-decoration: line-through;
}
.st-undone.col-green .badge {
  color: var(--green);
}
.st-undone.col-amber .badge {
  color: var(--amber);
}
.st-undone.col-red .badge,
.st-compensated .badge {
  color: var(--red);
}
.st-conflict .badge {
  cursor: pointer;
  background: transparent;
  border-color: rgba(252, 187, 0, 0.55);
  color: var(--amber);
}
.st-conflict::before {
  background: var(--amber);
}
.st-failed .badge {
  background: transparent;
  border-color: rgba(251, 44, 54, 0.5);
  color: var(--red);
}
.st-failed::before {
  background: var(--red);
}

.struck {
  opacity: 0.5;
}
.struck .title {
  color: var(--text-2);
  text-decoration-color: var(--text-2);
}
.st-compensated .title {
  text-decoration-color: var(--red);
}
.st-compensated .note {
  color: var(--red);
  opacity: 0.85;
}

.preview {
  opacity: 0.55;
}
.preview .title {
  text-decoration-color: rgba(237, 237, 237, 0.35);
}

@keyframes pulse {
  50% {
    border-color: rgba(251, 44, 54, 0.85);
  }
}

:root.stage .row:not(.st-compensated):not(.st-conflict) .note,
:root.stage .service-name,
:root.stage .klass .label {
  display: none;
}
:root.stage .row {
  grid-template-columns: 5.2rem 2.1rem minmax(0, 1fr) 1rem 10rem;
}
</style>
