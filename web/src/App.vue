<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { flags, params, type ConflictChoice, type DemoKind } from './api'
import {
  actions,
  confirm,
  connect,
  demoAct,
  reset,
  resolveConflict,
  rewindable,
  toast,
  undoLast,
} from './timeline'
import AppHeader from './components/AppHeader.vue'
import TaskCards from './components/TaskCards.vue'
import ServicePanel from './components/ServicePanel.vue'
import ActionRow from './components/ActionRow.vue'
import Scrubber from './components/Scrubber.vue'
import ConflictDialog from './components/ConflictDialog.vue'
import ConnectionBanner from './components/ConnectionBanner.vue'
import WorldGrid from './components/WorldGrid.vue'

/** Second-screen demo world (`?world=1`) — full-viewport grid, no timeline chrome. */
const worldMode = params.get('world') === '1'

if (flags.stage && !worldMode) document.documentElement.classList.add('stage')

/** Stop being previewed on the scrubber while dragging. */
const preview = ref<number | null>(null)
const newestFirst = computed(() => [...actions.value].reverse())
const previewIds = computed(() => {
  const k = preview.value
  if (k === null) return new Set<number>()
  return new Set(actions.value.slice(k).filter(rewindable).map((a) => a.id))
})

/** Requests in flight per row, so buttons can't be double-clicked. */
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

// Conflict dialog: opens by itself for each conflict; Esc defers it until you click the row.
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

function onKey(e: KeyboardEvent) {
  if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey || e.key.toLowerCase() !== 'z') return
  const t = e.target as HTMLElement | null
  if (t && (t.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(t.tagName))) return
  e.preventDefault()
  if (conflictAction.value) return
  undoLast()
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
    <AppHeader />
    <TaskCards />

    <main class="timeline">
      <div class="page split">
        <div class="journal">
          <div v-if="actions.length" class="cols label" aria-hidden="true">
            <span>time</span>
            <span>service</span>
            <span>action · undo</span>
            <span>class</span>
            <span class="right">status</span>
          </div>

          <TransitionGroup name="row" tag="div" class="rows" :class="{ none: !actions.length }">
            <ActionRow
              v-for="a in newestFirst"
              :key="a.id"
              :action="a"
              :preview="previewIds.has(a.id)"
              :busy="busy.has(a.id)"
              @confirm="(approve) => withBusy(a.id, () => confirm(a.id, approve))"
              @conflict="openConflict(a.id)"
            />
          </TransitionGroup>

          <div v-if="!actions.length" class="empty">
            <div class="empty-caps"><span class="kbd big">Strg</span><span class="kbd big">Z</span></div>
            <p>No agent actions yet. Pick a task card.</p>
          </div>
        </div>

        <ServicePanel class="services" />
      </div>
    </main>

    <footer class="dock">
      <div v-if="flags.dev" class="dev">
        <span class="label">dev</span>
        <button v-for="k in DEMO_KINDS" :key="k" class="btn small" @click="demoAct(k)">+ {{ k }}</button>
        <button class="btn small danger reset" @click="reset()">reset</button>
      </div>
      <Scrubber v-model:preview="preview" />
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
  display: grid;
  grid-template-rows: auto auto minmax(0, 1fr) auto;
}
.timeline {
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: #2a2a2a transparent;
}
.page {
  max-width: var(--page);
  margin: 0 auto;
  padding: 1.25rem 1.5rem 2rem;
}
.page.split {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(16rem, 22rem);
  gap: 1rem;
  align-items: start;
}
.journal {
  min-width: 0;
}
.services {
  position: sticky;
  top: 0.75rem;
  max-height: calc(100vh - 14rem);
}

@media (max-width: 960px) {
  .page.split {
    grid-template-columns: 1fr;
  }
  .services {
    position: static;
    max-height: none;
    order: -1;
  }
}
.cols {
  display: grid;
  grid-template-columns: 5.4rem 7.2rem minmax(0, 1fr) 5.6rem 10.5rem;
  column-gap: 1.25rem;
  padding: 0 1.25rem 0.6rem;
}
.cols .right {
  text-align: right;
}
.rows {
  position: relative;
  background: rgba(15, 15, 15, 0.7);
  border: 1px solid var(--line);
  border-radius: 10px;
  overflow: hidden;
}
.rows.none {
  display: none;
}
.rows > :last-child {
  border-bottom: 0;
}
.empty {
  display: grid;
  place-items: center;
  gap: 1rem;
  padding: 7rem 1rem;
  text-align: center;
}
.empty p {
  margin: 0;
  font-size: 1.05rem;
  color: var(--text-2);
}
.empty-caps {
  display: flex;
  gap: 0.4rem;
  opacity: 0.6;
}
.kbd.big {
  font-size: 1rem;
  padding: 0.3em 0.7em;
  border-bottom-width: 3px;
}

.dock {
  position: relative;
  border-top: 1px solid var(--line);
  background: rgba(8, 8, 8, 0.92);
  backdrop-filter: blur(8px);
}
.dev {
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.6rem 1.5rem 0;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.dev .label {
  margin-right: 0.4rem;
  color: var(--amber);
}
.dev .reset {
  margin-left: auto;
}

.toast {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 0.9rem);
  transform: translateX(-50%);
  z-index: 60;
  max-width: min(40rem, calc(100vw - 2rem));
  padding: 0.5rem 0.85rem;
  font-size: 0.78rem;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-radius: 8px;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.6);
}
.toast.error {
  color: var(--red);
  border-color: rgba(248, 113, 113, 0.35);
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

/* rows arriving / reordering */
.row-enter-active {
  transition:
    opacity 220ms var(--ease),
    transform 220ms var(--ease);
}
.row-enter-from {
  opacity: 0;
  transform: translateY(-6px);
}
.row-move {
  transition: transform 220ms var(--ease);
}
.row-leave-active {
  display: none;
}

:root.stage .cols {
  grid-template-columns: 5.4rem 1.5rem minmax(0, 1fr) 1rem 10.5rem;
}
:root.stage .cols span:nth-child(2),
:root.stage .cols span:nth-child(4) {
  visibility: hidden;
}
</style>
