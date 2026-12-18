<script setup lang="ts">
import { computed } from 'vue'
import { agentReady, agentRun, agentRunning, runCard, taskCards } from '../timeline'

const cards = computed(() => taskCards.value ?? [])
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
  <section class="task-cards v-border" aria-label="Task cards">
    <div class="head">
      <span class="label">task cards</span>
      <span v-if="!agentReady" class="hint mono">agent offline</span>
      <span v-else-if="runningN !== null" class="hint mono running">
        <span class="spinner" />
        step: {{ stepHint }}
      </span>
      <span v-else class="hint">click one to run</span>
    </div>
    <div class="grid">
      <button
        v-for="c in cards"
        :key="c.n"
        type="button"
        class="card"
        :class="{ running: runningN === c.n, dim: runningN !== null && runningN !== c.n }"
        :disabled="!agentReady || (agentRunning && runningN !== c.n)"
        :title="c.prompt"
        @pointermove="onMove"
        @click="runCard(c.n)"
      >
        <span class="num mono">{{ c.n }}</span>
        <span class="title">{{ c.title }}</span>
        <span v-if="runningN === c.n" class="spinner" aria-hidden="true" />
      </button>
      <div v-if="!cards.length" class="empty mono">loading cards…</div>
    </div>
  </section>
</template>

<style scoped>
.task-cards {
  padding: 0.65rem 0.75rem 0.7rem;
  background: var(--surface);
  border-radius: var(--radius-card);
}
.head {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}
.hint {
  font-size: 0.72rem;
  color: var(--text-3);
}
.hint.running {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--green);
}
.grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 0.4rem;
}
.card {
  --mx: 50%;
  --my: 50%;
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 0.4rem;
  min-height: 2.85rem;
  padding: 0.45rem 0.5rem;
  text-align: left;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid transparent;
  border-radius: var(--radius-inner);
  cursor: pointer;
  overflow: hidden;
  box-shadow: none;
  transition:
    background var(--dur) var(--ease),
    border-color var(--dur) var(--ease),
    opacity var(--dur) var(--ease);
}
.card::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  padding: 1px;
  background: radial-gradient(
    120px circle at var(--mx) var(--my),
    rgba(237, 237, 237, 0.22),
    transparent 55%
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
  background: var(--surface-3);
}
.card:disabled {
  cursor: not-allowed;
}
.card.dim {
  opacity: 0.45;
}
.card.running {
  border-color: var(--green);
  background: rgba(0, 210, 148, 0.06);
}
.card.running::before {
  opacity: 0;
}
.num {
  font-size: 0.68rem;
  color: var(--text-3);
  line-height: 1.4;
  flex: none;
}
.title {
  flex: 1;
  min-width: 0;
  font-size: 0.76rem;
  font-weight: 500;
  line-height: 1.3;
  letter-spacing: -0.01em;
}
.card .spinner {
  margin-top: 0.15rem;
  margin-left: auto;
}
.empty {
  grid-column: 1 / -1;
  padding: 0.5rem 0;
  font-size: 0.74rem;
  color: var(--text-3);
}

@media (max-width: 900px) {
  .grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 520px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
