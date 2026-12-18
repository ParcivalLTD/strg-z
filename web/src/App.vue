<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { flags, params, type ConflictChoice, type DemoKind } from './api'
import {
  actions,
  confirm,
  connect,
  demoAct,
  inEffect,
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

const liveCount = computed(() => actions.value.filter(rewindable).length)
const previewCount = computed(() => {
  const k = preview.value
  if (k === null) return null
  return actions.value.slice(0, k).filter(rewindable).length
})
const heldCount = computed(() => actions.value.filter((a) => a.status === 'held').length)
const conflictCount = computed(() => actions.value.filter((a) => a.status === 'conflict').length)
const pad2 = (n: number) => String(n).padStart(2, '0')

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

    <div class="editorial">
      <div class="editorial-inner">
        <div class="claim">
          <div class="eyebrow mono">REALITY REWIND PROXY · MCP</div>
          <p class="headline">
            <strong>Agents that take it back.</strong>
            <span> Every real-world action logged, held, and verified on rewind.</span>
          </p>
        </div>
        <div class="telemetry mono" aria-label="Action telemetry">
          <span class="tel c-green"><span class="dot" />{{ pad2(liveCount) }} IN EFFECT</span>
          <span class="sep">·</span>
          <span class="tel c-amber"><span class="dot" />{{ pad2(heldCount) }} HELD</span>
          <span class="sep">·</span>
          <span class="tel c-red"><span class="dot" />{{ pad2(conflictCount) }} CONFLICT</span>
          <span class="sep class-sep">·</span>
          <span class="tel soft">{{ pad2(inEffect.green) }}G {{ pad2(inEffect.amber) }}A {{ pad2(inEffect.red) }}R</span>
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
              <pre class="empty-ascii mono" aria-hidden="true">STRG+Z</pre>
              <p class="empty-copy">
                <strong>Clean slate.</strong>
                <span> Pick a task card above or speak to Mazed.</span>
              </p>
            </div>
          </section>
        </div>

        <aside class="col-side">
          <AsciiCounter :live="liveCount" :preview="previewCount" @reset="reset()" />
          <ServicePanel class="services" />
        </aside>
      </div>
    </main>

    <AsciiDivider />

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
  grid-template-rows: auto auto auto minmax(0, 1fr) auto auto;
  min-height: 0;
}

.editorial {
  border-bottom: 1px solid transparent;
}
.editorial-inner {
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.55rem 1.25rem 0.35rem;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.25rem;
}
.eyebrow {
  font-size: 0.62rem;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--eyebrow);
  margin-bottom: 0.2rem;
}
.headline {
  margin: 0;
  font-size: 0.95rem;
  line-height: 1.35;
  max-width: 42rem;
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
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 0.35rem 0.45rem;
  font-size: 0.68rem;
  letter-spacing: 0.04em;
  font-variant-numeric: tabular-nums;
  color: var(--text-2);
  flex: none;
}
.tel {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}
.tel.soft {
  color: var(--text-3);
}
.sep {
  color: var(--text-3);
}
.class-sep {
  margin-left: 0.15rem;
}

.workspace {
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: var(--surface-3) transparent;
}
.page {
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.35rem 1.25rem 0.5rem;
}
.page.bento {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 380px;
  gap: 12px;
  align-items: start;
}
.col-main {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}
.col-side {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
  position: sticky;
  top: 0.35rem;
  max-height: calc(100vh - 12rem);
}
.services {
  flex: 1;
  min-height: 0;
  max-height: 100%;
}

@media (max-width: 1024px) {
  .page.bento {
    grid-template-columns: 1fr;
  }
  .col-side {
    position: static;
    max-height: none;
    order: -1;
  }
}

.tape {
  background: var(--surface);
  border-radius: var(--radius-card);
  overflow: hidden;
  min-height: 8rem;
}
.cols {
  display: grid;
  grid-template-columns: 5.2rem 7rem minmax(0, 1fr) 5.2rem 10rem;
  column-gap: 1rem;
  padding: 0.55rem 1rem 0.4rem;
}
.cols .right {
  text-align: right;
}
.rows {
  position: relative;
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
  gap: 0.65rem;
  padding: 3.5rem 1rem;
  text-align: center;
}
.empty-ascii {
  margin: 0;
  font-size: 1.1rem;
  letter-spacing: 0.35em;
  color: var(--text-3);
}
.empty-copy {
  margin: 0;
  font-size: 0.92rem;
}
.empty-copy strong {
  font-weight: 500;
  color: var(--text);
}
.empty-copy span {
  color: var(--text-2);
}

.dock {
  position: relative;
  padding: 0 1.25rem 0.75rem;
}
.dock-inner {
  max-width: var(--page);
  margin: 0 auto;
}
.dev {
  max-width: var(--page);
  margin: 0 auto 0.45rem;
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
  padding: 0.45rem 0.8rem;
  font-size: 0.76rem;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-inner);
  box-shadow: none;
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

:root.stage .cols {
  grid-template-columns: 5.2rem 2.1rem minmax(0, 1fr) 1rem 10rem;
}
:root.stage .cols span:nth-child(2),
:root.stage .cols span:nth-child(4) {
  visibility: hidden;
}
:root.stage .editorial .headline span,
:root.stage .telemetry .soft,
:root.stage .class-sep {
  display: none;
}
</style>
