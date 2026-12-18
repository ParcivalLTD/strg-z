<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { flags, params, type ConflictChoice, type DemoKind } from './api'
import {
  actions,
  agentReady,
  agentRunning,
  confirm,
  connect,
  demoAct,
  reset,
  resolveConflict,
  rewindable,
  rewinding,
  rewindProgress,
  rewindTo,
  runCard,
  taskCards,
  toast,
  undoLast,
} from './timeline'
import History from './components/History.vue'
import TaskButtons from './components/TaskButtons.vue'
import ConflictDialog from './components/ConflictDialog.vue'
import ConnectionBanner from './components/ConnectionBanner.vue'
import VoiceCallPanel from './components/VoiceCallPanel.vue'
import WorldGrid from './components/WorldGrid.vue'
import ServiceGlyph from './components/ServiceGlyph.vue'

const worldMode = params.get('world') === '1'
if (flags.stage && !worldMode) document.documentElement.classList.add('stage')

const total = computed(() => actions.value.length)
const live = computed(() => actions.value.filter(rewindable).length)
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
const hhmm = (iso: string) =>
  new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', hour12: false })

const NEEDS_YOU = new Set(['pending', 'conflict', 'failed'])
const needsYou = computed(() => actions.value.filter((a) => NEEDS_YOU.has(a.status)).length)
const unit = computed(() => {
  if (rewinding.value) return 'Undoing…'
  if (!live.value && !needsYou.value) return 'Everything undone'
  return `${live.value === 1 ? 'change' : 'changes'} in effect`
})
const heading = computed(() => (total.value ? `${live.value} ${unit.value}` : 'Nothing to undo yet'))
const subline = computed(() => {
  if (!total.value) return ''
  if (rewinding.value) {
    const { done, total: t } = rewindProgress.value
    return `${Math.min(done + 1, t)} of ${t} · each one checked in the real app`
  }
  return `Grok made ${plural(total.value, 'change', 'changes')} since ${hhmm(actions.value[0].ts)}`
})

const busy = reactive(new Set<number>())
async function withBusy(id: number, p: () => Promise<unknown>) {
  if (busy.has(id)) return
  busy.add(id)
  try {
    await p()
  } finally {
    busy.delete(id)
  }
}

const deferred = reactive(new Set<number>())
const forced = ref<number | null>(null)
const conflictAction = computed(() => {
  const open = actions.value.filter((a) => a.status === 'conflict')
  return open.find((a) => a.id === forced.value) ?? open.find((a) => !deferred.has(a.id)) ?? null
})
function closeConflict() {
  const a = conflictAction.value
  if (a) deferred.add(a.id)
  forced.value = null
}
function openConflict(id: number) {
  deferred.delete(id)
  forced.value = id
}
function chooseConflict(choice: ConflictChoice) {
  const a = conflictAction.value
  if (!a) return
  withBusy(a.id, () => resolveConflict(a.id, choice)).then(() => {
    if (forced.value === a.id) forced.value = null
  })
}

function typing(t: EventTarget | null) {
  const el = t as HTMLElement | null
  return !!el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName))
}
function onKey(e: KeyboardEvent) {
  if (typing(e.target)) return
  const mod = e.ctrlKey || e.metaKey
  if (mod && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'z') {
    e.preventDefault()
    if (!conflictAction.value) undoLast()
    return
  }
  if (mod || e.altKey || conflictAction.value) return
  const n = Number(e.key)
  if (n >= 1 && n <= 9 && !agentRunning.value && agentReady.value && taskCards.value?.some((c) => c.n === n)) {
    runCard(n)
  }
}

const DEMO_KINDS: DemoKind[] = ['event', 'post', 'payment', 'email', 'card']

let unsubscribe: (() => void) | undefined
onMounted(() => {
  if (worldMode) return
  unsubscribe = connect()
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  unsubscribe?.()
  window.removeEventListener('keydown', onKey)
})
</script>

<template>
  <WorldGrid v-if="worldMode" />
  <div v-else class="app">
    <ConnectionBanner />

    <div class="page">
      <header class="top">
        <span class="brand">
          <span class="logo" aria-hidden="true"><ServiceGlyph service="undo" /></span>
          <span class="name">Strg+Z</span>
        </span>
        <span v-if="flags.mock" class="chip amber">Demo data</span>
        <span class="spacer" />
        <VoiceCallPanel />
        <a
          class="btn icon second"
          href="?world=1"
          target="_blank"
          rel="noopener"
          aria-label="Open the second screen"
          title="Open the second screen"
        >
          <ServiceGlyph service="screen" />
        </a>
      </header>

      <div v-if="flags.dev" class="dev">
        <span class="label">Dev</span>
        <button v-for="k in DEMO_KINDS" :key="k" type="button" class="btn small" @click="demoAct(k)">{{ k }}</button>
        <button type="button" class="btn small" @click="reset()">Reset</button>
      </div>

      <section class="hero" :class="{ quiet: !total }" aria-live="polite">
        <div class="tally">
          <h1 class="heading" :class="{ 'sr-only': !total }">
            <template v-if="total">
              <span class="count" :class="{ zero: !live }">{{ live }}</span>
              <span class="unit">{{ unit }}</span>
            </template>
            <template v-else>{{ heading }}</template>
          </h1>
          <p v-if="subline" class="subline">
            {{ subline }}<span v-if="needsYou && !rewinding" class="needs"> · {{ needsYou }} {{ needsYou === 1 ? 'needs' : 'need' }} you</span>
          </p>
        </div>
        <Transition name="pop">
          <button v-if="live && !rewinding" type="button" class="btn primary big" @click="rewindTo(0)">
            <ServiceGlyph service="undo" />
            Undo everything
          </button>
        </Transition>
      </section>

      <main class="main">
        <History
          :busy-ids="busy"
          @confirm="(id, approve) => withBusy(id, () => confirm(id, approve))"
          @conflict="openConflict"
        />
      </main>
    </div>

    <footer class="dock">
      <TaskButtons />
    </footer>

    <Transition name="toast">
      <div v-if="toast" :key="toast.key" class="toast" :class="toast.kind" role="status">{{ toast.text }}</div>
    </Transition>

    <ConflictDialog
      :action="conflictAction"
      :busy="conflictAction ? busy.has(conflictAction.id) : false"
      @choose="chooseConflict"
      @close="closeConflict"
    />
  </div>
</template>

<style scoped>
.app {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.page {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: var(--page);
  margin: 0 auto;
  padding: 1.25rem 1.5rem 0;
}
.top {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.brand {
  --glyph: 1rem;
  display: inline-flex;
  align-items: center;
  gap: 0.6rem;
  font-weight: 500;
}
.logo {
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  color: var(--on-primary);
  background: var(--primary);
  border-radius: 50%;
}
.spacer {
  flex: 1;
}
.second {
  flex: none;
  color: var(--text-2);
}
.second:hover {
  color: var(--text);
}
.dev {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem;
  margin-top: 1rem;
}

.hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.5rem;
  margin: 3rem 0 1.5rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--line);
}
.hero.quiet {
  margin: 0;
  padding: 0;
  border: 0;
}
.heading {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
  margin: 0;
  font-weight: 500;
}
.count {
  font-size: 5rem;
  line-height: 0.9;
  letter-spacing: -0.04em;
  font-variant-numeric: tabular-nums;
  transition: color var(--dur) var(--ease);
}
.count.zero {
  color: var(--line-strong);
}
.unit {
  font-size: 1.375rem;
  line-height: 1.2;
}
.subline {
  margin: 0.75rem 0 0;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
}
.needs {
  color: var(--text);
  font-weight: 500;
}
.big {
  --glyph: 1.125rem;
  flex: none;
  height: 3.25rem;
  padding: 0 1.6rem 0 1.3rem;
  font-size: 1rem;
}
.pop-enter-active,
.pop-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: scale(0.94);
}

.main {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-bottom: 7rem;
  scrollbar-width: thin;
}

/* the task dock floats over the list */
.dock {
  position: fixed;
  left: 50%;
  bottom: 1.25rem;
  z-index: 30;
  max-width: calc(100vw - 2rem);
  padding: 0.35rem;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow-dock);
  transform: translateX(-50%);
}

.toast {
  position: fixed;
  left: 50%;
  top: 1.25rem;
  transform: translateX(-50%);
  z-index: 60;
  max-width: min(36rem, calc(100vw - 2rem));
  padding: 0.7rem 1.25rem;
  font-size: 0.9375rem;
  color: var(--on-primary);
  background: var(--primary);
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow);
}
.toast.error {
  background: var(--red);
}
.toast-enter-active,
.toast-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translate(-50%, -8px) scale(0.96);
}
:root.stage .second {
  display: none;
}
@media (max-width: 480px) {
  .top .chip {
    display: none;
  }
}
@media (max-width: 760px) {
  .app,
  .page,
  .main {
    height: auto;
    overflow: visible;
  }
  .hero {
    flex-direction: column;
    align-items: stretch;
    margin-top: 2rem;
  }
  .count {
    font-size: 3.5rem;
  }
  .unit {
    font-size: 1.125rem;
  }
}
</style>
