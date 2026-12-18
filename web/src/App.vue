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

const worldMode = params.get('world') === '1'
if (flags.stage && !worldMode) document.documentElement.classList.add('stage')

const total = computed(() => actions.value.length)
const live = computed(() => actions.value.filter(rewindable).length)
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
const hhmm = (iso: string) =>
  new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', hour12: false })

const heading = computed(() => {
  if (rewinding.value) {
    const { done, total: t } = rewindProgress.value
    return `Undoing ${Math.min(done + 1, t)} of ${t}…`
  }
  if (!total.value) return 'Nothing to undo yet'
  return `Grok made ${plural(total.value, 'change', 'changes')}`
})
const subline = computed(() => {
  if (rewinding.value) return 'Newest first. Each one is checked in the real app.'
  if (!total.value) return 'Strg+Z keeps every change your AI agent makes undoable.'
  const since = `since you sat down at ${hhmm(actions.value[0].ts)}`
  if (!live.value) return `Everything is undone · ${since}`
  return `${live.value} still in effect · ${since}`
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
  if (n >= 1 && n <= 6 && !agentRunning.value && agentReady.value && taskCards.value?.some((c) => c.n === n)) {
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
      <div class="brand">
        <span class="name">Strg+Z</span>
        <span class="tagline">Undo for your AI agent</span>
        <span v-if="flags.mock" class="demo-tag">Demo data</span>
      </div>

      <header class="summary">
        <div aria-live="polite">
          <h1 class="heading">{{ heading }}</h1>
          <p class="subline">{{ subline }}</p>
        </div>
        <button v-if="live && !rewinding" type="button" class="btn primary" @click="rewindTo(0)">
          Undo everything
        </button>
      </header>

      <main class="main">
        <History
          :busy-ids="busy"
          @confirm="(id, approve) => withBusy(id, () => confirm(id, approve))"
          @conflict="openConflict"
        />
      </main>
    </div>

    <footer class="footer">
      <div class="page footer-inner">
        <div v-if="flags.dev" class="dev">
          <span class="label">Dev</span>
          <button v-for="k in DEMO_KINDS" :key="k" type="button" class="btn small" @click="demoAct(k)">Add {{ k }}</button>
          <button type="button" class="btn small" @click="reset()">Reset</button>
        </div>
        <div class="bar">
          <TaskButtons />
          <div class="side">
            <VoiceCallPanel />
            <a class="second" href="?world=1" target="_blank" rel="noopener">Open the second screen</a>
          </div>
        </div>
      </div>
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
  width: 100%;
  max-width: var(--page);
  margin: 0 auto;
  padding: 0 1.5rem;
}
.app > .page {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding-top: 1.5rem;
}
.brand {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
}
.name {
  font-weight: 500;
}
.tagline {
  font-size: 0.875rem;
  color: var(--text-2);
}
.demo-tag {
  margin-left: auto;
  font-size: 0.8125rem;
  color: var(--amber);
  padding: 0.1rem 0.55rem;
  background: var(--amber-bg);
  border-radius: var(--radius-pill);
}
.summary {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin: 2rem 0 1rem;
}
.heading {
  margin: 0;
  font-size: 1.75rem;
  font-weight: 500;
  letter-spacing: -0.01em;
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
}
.subline {
  margin: 0.3rem 0 0;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
}
.main {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-bottom: 1.5rem;
}
.footer {
  flex: none;
  background: var(--surface);
  border-top: 1px solid var(--line);
}
.footer-inner {
  padding-top: 1rem;
  padding-bottom: 1rem;
}
.bar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.5rem;
}
.side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.5rem;
  flex: none;
}
.second {
  font-size: 0.875rem;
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
  margin-bottom: 0.9rem;
}
.toast {
  position: fixed;
  left: 50%;
  bottom: 7.5rem;
  transform: translateX(-50%);
  z-index: 60;
  max-width: min(36rem, calc(100vw - 2rem));
  padding: 0.6rem 1rem;
  font-size: 0.9375rem;
  color: var(--on-primary);
  background: var(--primary);
  border-radius: var(--radius);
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
  transform: translate(-50%, 6px);
}
:root.stage .tagline,
:root.stage .second {
  display: none;
}
@media (max-width: 760px) {
  .app,
  .app > .page,
  .main {
    height: auto;
    overflow: visible;
  }
  .summary {
    flex-wrap: wrap;
    align-items: flex-start;
  }
  .heading {
    font-size: 1.375rem;
  }
  .bar {
    flex-direction: column;
    align-items: stretch;
  }
  .side {
    align-items: flex-start;
  }
}
</style>
