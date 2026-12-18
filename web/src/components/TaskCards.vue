<script setup lang="ts">
import { computed } from 'vue'
import { agentReady, agentRun, agentRunning, runCard, taskCards } from '../timeline'

const META: Record<number, { short: string; tag: string }> = {
  1: { short: 'Coffee with Anna', tag: 'Calendar · amber' },
  2: { short: 'Stand-up post', tag: 'Slack · green' },
  3: { short: 'Workshop invoice', tag: 'Stripe auth · green' },
  4: { short: 'Team offsite', tag: '4 apps · multi-step' },
  5: { short: 'Broken heating', tag: 'Gmail · 120s hold' },
  6: { short: 'Project board', tag: 'Unknown tool · inferred' },
}

const cards = computed(() =>
  (taskCards.value ?? []).map((c) => ({
    ...c,
    short: META[c.n]?.short ?? c.title,
    tag: META[c.n]?.tag ?? '',
  })),
)
const runningN = computed(() =>
  agentRunning.value && agentRun.value?.card != null ? agentRun.value.card : null,
)
const stepHint = computed(() => {
  const e = agentRun.value
  if (!e || !agentRunning.value) return null
  if (e.state === 'step' && e.tool) return e.tool
  return 'running…'
})

function onMove(e: MouseEvent) {
  const el = e.currentTarget as HTMLElement
  const r = el.getBoundingClientRect()
  el.style.setProperty('--mx', `${e.clientX - r.left}px`)
  el.style.setProperty('--my', `${e.clientY - r.top}px`)
}
</script>

<template>
  <section class="task-cards" aria-label="Task cards">
    <div class="head">
      <span class="label">task cards</span>
      <span v-if="!agentReady" class="hint mono">agent offline</span>
      <span v-else-if="runningN !== null" class="hint mono running">
        <span class="spinner" />
        running #{{ runningN }} · {{ stepHint }}
      </span>
      <span v-else class="hint">Click a scenario to run Grok through the proxy</span>
    </div>
    <div class="grid">
      <button
        v-for="c in cards"
        :key="c.n"
        type="button"
        class="card v-border"
        :class="{ running: runningN === c.n, dim: runningN !== null && runningN !== c.n }"
        :disabled="!agentReady || (agentRunning && runningN !== c.n)"
        :title="c.prompt"
        @pointermove="onMove"
        @click="runCard(c.n)"
      >
        <div class="card-top">
          <span class="num mono">{{ String(c.n).padStart(2, '0') }}</span>
          <span v-if="runningN === c.n" class="spinner" aria-hidden="true" />
          <span v-else class="arrow mono" aria-hidden="true">↗</span>
        </div>
        <div class="title">{{ c.short }}</div>
        <div v-if="c.tag" class="tag mono">{{ c.tag }}</div>
      </button>
      <div v-if="!cards.length" class="empty mono">loading cards…</div>
    </div>
  </section>
</template>

<style scoped>
.task-cards {
  flex: none;
}
.head {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.55rem;
  padding: 0 0.15rem;
}
.hint {
  font-size: 0.76rem;
  color: var(--text-3);
}
.hint.running {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  color: var(--green);
}
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.card {
  --mx: 50%;
  --my: 50%;
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 0.75rem 0.9rem;
  text-align: left;
  color: var(--text);
  background: var(--surface);
  border: 0;
  border-radius: var(--radius-card);
  cursor: pointer;
  overflow: hidden;
  transition:
    background var(--dur) var(--ease),
    opacity var(--dur) var(--ease);
}
.card::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  padding: 1px;
  background: radial-gradient(
    220px circle at var(--mx) var(--my),
    rgba(237, 237, 237, 0.24),
    transparent 60%
  );
  -webkit-mask:
    linear-gradient(#000 0 0) content-box,
    linear-gradient(#000 0 0);
  mask:
    linear-gradient(#000 0 0) content-box,
    linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask-composite: exclude;
  pointer-events: none;
  opacity: 0;
  transition: opacity var(--dur) var(--ease);
}
.card:hover:not(:disabled)::before {
  opacity: 1;
}
.card:hover:not(:disabled) {
  background: var(--surface-2);
}
.card:hover:not(:disabled) .arrow {
  color: var(--text);
  transform: translate(1px, -1px);
}
.card:disabled {
  cursor: not-allowed;
}
.card.dim {
  opacity: 0.42;
}
.card.running {
  background: rgba(0, 210, 148, 0.08);
}
.card.running::after {
  border-color: rgba(0, 210, 148, 0.45);
}
.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.15rem;
}
.num {
  font-size: 0.68rem;
  color: var(--text-3);
  letter-spacing: 0.04em;
}
.arrow {
  font-size: 0.72rem;
  color: var(--text-3);
  transition:
    color var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.title {
  font-size: 0.9rem;
  font-weight: 500;
  line-height: 1.25;
  letter-spacing: -0.01em;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tag {
  font-size: 0.66rem;
  color: var(--text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.empty {
  grid-column: 1 / -1;
  padding: 0.75rem 0;
  font-size: 0.78rem;
  color: var(--text-3);
}

:root.stage .card {
  padding: 0.5rem 0.7rem;
}
:root.stage .tag {
  display: none;
}
@media (max-width: 720px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
