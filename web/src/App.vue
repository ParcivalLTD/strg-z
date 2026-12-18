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
  runCard,
  taskCards,
  toast,
  undoLast,
} from './timeline'
import Tape from './components/Tape.vue'
import TaskKeys from './components/TaskKeys.vue'
import Inspector from './components/Inspector.vue'
import ConflictDialog from './components/ConflictDialog.vue'
import ConnectionBanner from './components/ConnectionBanner.vue'
import VoiceCallPanel from './components/VoiceCallPanel.vue'
import WorldGrid from './components/WorldGrid.vue'

const worldMode = params.get('world') === '1'
if (flags.stage && !worldMode) document.documentElement.classList.add('stage')

const preview = ref<number | null>(null)
const liveCount = computed(() => actions.value.filter(rewindable).length)
const willUndo = computed(() =>
  preview.value === null ? 0 : actions.value.slice(preview.value).filter(rewindable).length,
)
const unit = computed(() => {
  if (rewinding.value) {
    const { done, total } = rewindProgress.value
    return `rewinding ${done}/${total}`
  }
  if (preview.value !== null) return willUndo.value ? 'release to undo' : 'nothing to undo'
  return 'in effect'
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

const selectedId = ref<number | null>(null)
const selected = computed(() => actions.value.find((a) => a.id === selectedId.value) ?? null)
function select(id: number) {
  const a = actions.value.find((x) => x.id === id)
  if (a?.status === 'conflict') openConflict(id)
  selectedId.value = selectedId.value === id ? null : id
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
  if (mod || e.altKey) return
  if (e.key === 'Escape' && selectedId.value !== null) {
    selectedId.value = null
    return
  }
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

    <header class="top">
      <div class="mark" aria-label="Strg+Z">
        <span class="cap">Strg</span><span class="plus">+</span><span class="cap">Z</span>
        <span v-if="flags.mock" class="tag mono">simulated</span>
      </div>
      <div class="count" aria-live="polite">
        <span class="num">{{ liveCount }}</span>
        <span v-if="willUndo" class="minus">−{{ willUndo }}</span>
        <span class="unit mono">{{ unit }}</span>
      </div>
    </header>

    <main class="stage-area">
      <Tape
        v-model:preview="preview"
        :selected="selectedId"
        :busy-ids="busy"
        @select="select"
        @confirm="(id, approve) => withBusy(id, () => confirm(id, approve))"
      />
      <div class="under">
        <div class="legend mono" aria-label="Colours">
          <span><i class="g" />clean undo</span>
          <span><i class="a" />leaves a trace</span>
          <span><i class="r" />correction only</span>
        </div>
        <a class="world mono" href="?world=1" target="_blank" rel="noopener">second screen ↗</a>
      </div>
      <div class="insp-slot">
        <Inspector
          :action="selected"
          :busy="selected ? busy.has(selected.id) : false"
          @close="selectedId = null"
          @confirm="(approve) => selected && withBusy(selected.id, () => confirm(selected!.id, approve))"
          @conflict="selected && openConflict(selected.id)"
        />
      </div>
    </main>

    <footer class="bottom">
      <div v-if="flags.dev" class="dev">
        <span class="label">dev</span>
        <button v-for="k in DEMO_KINDS" :key="k" class="btn small" @click="demoAct(k)">+ {{ k }}</button>
        <button class="btn small danger" @click="reset()">reset</button>
      </div>
      <div class="bar">
        <TaskKeys />
        <div class="right">
          <VoiceCallPanel />
          <button type="button" class="undo" title="Undo the newest action" @click="undoLast()">
            <span class="cap">Ctrl</span><span class="cap">Z</span>
          </button>
        </div>
      </div>
      <Transition name="toast">
        <div v-if="toast" :key="toast.key" class="toast mono" :class="toast.kind" role="status">
          {{ toast.text }}
        </div>
      </Transition>
    </footer>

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
}

.top {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  padding: 1.4rem 3rem 0;
}
.mark {
  display: flex;
  align-items: center;
  gap: 0.3rem;
}
.cap {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.9rem;
  height: 1.8rem;
  padding: 0 0.5rem;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-bottom-width: 2px;
  border-radius: 6px;
}
.plus {
  color: var(--text-3);
  font-size: 0.8rem;
}
.tag {
  margin-left: 0.6rem;
  font-size: 0.68rem;
  color: var(--amber);
}
.count {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
  font-variant-numeric: tabular-nums;
}
.num {
  font-size: 3.4rem;
  line-height: 0.9;
  font-weight: 500;
  letter-spacing: -0.04em;
}
.minus {
  font-size: 1.6rem;
  font-weight: 500;
  color: var(--red);
}
.unit {
  font-size: 0.75rem;
  color: var(--text-2);
  min-width: 7.5rem;
}

.stage-area {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.under {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 3rem;
  margin-top: 0.4rem;
}
.legend {
  display: flex;
  gap: 1.2rem;
  font-size: 0.7rem;
  color: var(--text-2);
}
.legend span {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}
.legend i {
  width: 0.45rem;
  height: 0.45rem;
  border-radius: 50%;
}
.legend .g {
  background: var(--green);
}
.legend .a {
  background: var(--amber);
}
.legend .r {
  background: var(--red);
}
.world {
  font-size: 0.7rem;
  color: var(--text-2);
  text-decoration: none;
}
.world:hover {
  color: var(--text);
}
.insp-slot {
  min-height: 4.2rem;
  padding: 1rem 3rem 0;
}

.bottom {
  position: relative;
  padding: 0.9rem 3rem 1.2rem;
  border-top: 1px solid var(--line);
}
.bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}
.right {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex: none;
}
.undo {
  display: inline-flex;
  gap: 0.25rem;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
  border-radius: 7px;
}
.undo:hover .cap {
  border-color: rgba(237, 237, 237, 0.45);
}
.dev {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin-bottom: 0.7rem;
}
.dev .label {
  margin-right: 0.3rem;
  color: var(--amber);
}

.toast {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 0.6rem);
  transform: translateX(-50%);
  z-index: 60;
  max-width: min(40rem, calc(100vw - 2rem));
  padding: 0.45rem 0.85rem;
  font-size: 0.78rem;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
}
.toast.error {
  color: var(--red);
  border-color: rgba(251, 44, 54, 0.35);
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
  transform: translate(-50%, -4px);
}

@media (max-width: 900px) {
  .top,
  .under,
  .insp-slot,
  .bottom {
    padding-left: 1.25rem;
    padding-right: 1.25rem;
  }
  .bar {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
