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
import AsciiDivider from './components/AsciiDivider.vue'
import AsciiCounter from './components/AsciiCounter.vue'

const worldMode = params.get('world') === '1'
if (flags.stage && !worldMode) document.documentElement.classList.add('stage')

const preview = ref<number | null>(null)
const newestFirst = computed(() => [...actions.value].reverse())
const previewIds = computed(() => {
  const k = preview.value
  if (k === null) return new Set<number>()
  return new Set(actions.value.slice(k).filter(rewindable).map((a) => a.id))
})

const liveCount = computed(() => actions.value.filter(rewindable).length)
const previewCount = computed(() => {
  const k = preview.value
  if (k === null) return null
  return actions.value.slice(0, k).filter(rewindable).length
})
const heldCount = computed(() => actions.value.filter((a) => a.status === 'held').length)
const conflictCount = computed(() => actions.value.filter((a) => a.status === 'conflict').length)
const pad2 = (n: number) => String(n).padStart(2, '0')

const CONNECTED_APPS = ['Calendar', 'Gmail', 'Slack', 'GitHub', 'Stripe', 'Project Board']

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

    <div class="editorial">
      <div class="editorial-inner">
        <div class="claim">
          <div class="eyebrow mono">MCP UNDO PROXY · REAL APPS</div>
          <h1 class="headline">
            <strong>Agents that take it back.</strong>
            <span> Every action logged, held, and verified on rewind.</span>
          </h1>
        </div>
        <div class="telemetry mono" aria-label="Action telemetry">
          <span class="tel"><span class="dot c-green" />{{ pad2(liveCount) }} LIVE</span>
          <span class="tel"><span class="dot c-amber" />{{ pad2(heldCount) }} HELD</span>
          <span class="tel"><span class="dot c-red" />{{ pad2(conflictCount) }} CONFLICT</span>
        </div>
      </div>
    </div>

    <AsciiDivider />

    <main class="workspace">
      <div class="page bento">
        <div class="col-main">
          <TaskCards />

          <section class="tape v-border" aria-label="Action tape">
            <div v-if="actions.length" class="cols label" aria-hidden="true">
              <span>time</span>
              <span>service</span>
              <span>action · undo</span>
              <span>class</span>
              <span class="right">status</span>
            </div>

            <div v-if="actions.length" class="tape-scroll">
              <TransitionGroup name="row" tag="div" class="rows">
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
            </div>

            <div v-else class="empty">
              <div class="empty-mark mono" aria-hidden="true">
                <span class="cap">Strg</span>
                <span class="plus">+</span>
                <span class="cap">Z</span>
              </div>
              <p class="empty-copy">
                <strong>Clean slate.</strong>
                <span> Run a task card above or speak to Mazed.</span>
              </p>
              <div class="empty-apps mono" aria-label="Connected services">
                <span v-for="app in CONNECTED_APPS" :key="app" class="app-pill">{{ app }}</span>
              </div>
            </div>
          </section>
        </div>

        <aside class="col-side">
          <AsciiCounter :live="liveCount" :preview="previewCount" @reset="reset()" />
          <ServicePanel class="services" />
        </aside>
      </div>
    </main>

    <footer class="dock">
      <div v-if="flags.dev" class="dev">
        <span class="label">dev</span>
        <button v-for="k in DEMO_KINDS" :key="k" class="btn small" @click="demoAct(k)">+ {{ k }}</button>
        <button class="btn small danger reset" @click="reset()">reset</button>
      </div>
      <div class="dock-inner">
        <Scrubber v-model:preview="preview" />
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
  display: grid;
  grid-template-rows: auto auto auto minmax(0, 1fr) auto;
  min-height: 0;
}

.editorial-inner {
  max-width: var(--page);
  margin: 0 auto;
  padding: 1.05rem 1.5rem 0.7rem;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.5rem;
}
.eyebrow {
  font-size: 0.68rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--eyebrow);
  margin-bottom: 0.3rem;
}
.headline {
  margin: 0;
  font-size: 1.38rem;
  font-weight: 400;
  line-height: 1.25;
  letter-spacing: -0.015em;
}
.headline strong {
  font-weight: 500;
  color: var(--text);
}
.headline span {
  color: var(--text-2);
}
.telemetry {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.7rem;
  letter-spacing: 0.05em;
  font-variant-numeric: tabular-nums;
  flex: none;
}
.tel {
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
  padding: 0.28rem 0.65rem;
  color: var(--text-2);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
}

.workspace {
  min-height: 0;
  overflow: hidden;
  display: flex;
}
.page {
  width: 100%;
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.6rem 1.5rem 0.85rem;
  min-height: 0;
}
.page.bento {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 390px;
  gap: 14px;
  height: 100%;
  align-items: stretch;
}
.col-main {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  min-height: 0;
  height: 100%;
}
.col-side {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  min-height: 0;
  height: 100%;
}

@media (max-width: 1024px) {
  .workspace {
    overflow-y: auto;
  }
  .page.bento {
    grid-template-columns: 1fr;
    height: auto;
  }
  .col-side {
    height: auto;
    order: -1;
  }
}

.tape {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border-radius: var(--radius-card);
  overflow: hidden;
}
.cols {
  display: grid;
  grid-template-columns: 5.2rem 7rem minmax(0, 1fr) 5.2rem 10rem;
  column-gap: 1rem;
  padding: 0.65rem 1.15rem 0.5rem;
  border-bottom: 1px solid var(--line);
  flex: none;
}
.cols .right {
  text-align: right;
}
.tape-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: var(--surface-3) transparent;
}
.rows {
  position: relative;
}
.rows > :last-child {
  border-bottom: 0;
}

.empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 2rem 1.5rem;
  text-align: center;
  background: radial-gradient(60% 55% at 50% 45%, rgba(237, 237, 237, 0.025), transparent 75%);
}
.empty-mark {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}
.empty-mark .cap {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 2.6rem;
  height: 2.3rem;
  padding: 0 0.75rem;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-bottom-width: 2px;
  border-radius: 7px;
}
.empty-mark .plus {
  font-size: 0.85rem;
  color: var(--text-3);
}
.empty-copy {
  margin: 0;
  font-size: 1.05rem;
  letter-spacing: -0.01em;
}
.empty-copy strong {
  font-weight: 500;
  color: var(--text);
}
.empty-copy span {
  color: var(--text-2);
}
.empty-apps {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.4rem;
  margin-top: 0.2rem;
}
.app-pill {
  font-size: 0.68rem;
  padding: 0.2rem 0.6rem;
  color: var(--text-3);
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
}

.dock {
  position: relative;
  padding: 0 1.5rem 1rem;
}
.dock-inner {
  max-width: var(--page);
  margin: 0 auto;
}
.dev {
  max-width: var(--page);
  margin: 0 auto 0.5rem;
  display: flex;
  align-items: center;
  gap: 0.45rem;
}
.dev .label {
  margin-right: 0.35rem;
  color: var(--amber);
}
.dev .reset {
  margin-left: auto;
}

.toast {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 0.5rem);
  transform: translateX(-50%);
  z-index: 60;
  max-width: min(40rem, calc(100vw - 2rem));
  padding: 0.45rem 0.85rem;
  font-size: 0.78rem;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-inner);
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

:root.stage .editorial-inner {
  padding: 0.45rem 1.25rem 0.35rem;
}
:root.stage .headline {
  font-size: 1.05rem;
}
:root.stage .headline span {
  display: none;
}
:root.stage .page.bento {
  grid-template-columns: minmax(0, 1fr) 340px;
}
:root.stage .cols {
  grid-template-columns: 5.2rem 2.1rem minmax(0, 1fr) 1rem 10rem;
}
:root.stage .cols span:nth-child(2),
:root.stage .cols span:nth-child(4) {
  visibility: hidden;
}
</style>
