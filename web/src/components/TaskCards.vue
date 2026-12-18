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
</script>

<template>
  <section class="task-cards" aria-label="Task cards">
    <div class="wrap">
      <div class="head">
        <span class="label">task cards</span>
        <span v-if="!agentReady" class="hint mono">agent offline</span>
        <span v-else-if="runningN !== null" class="hint mono running">
          <span class="spinner" />
          card {{ runningN }} · {{ stepHint }}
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
          @click="runCard(c.n)"
        >
          <span class="num mono">{{ c.n }}</span>
          <span class="title">{{ c.title }}</span>
          <span v-if="runningN === c.n" class="spinner" aria-hidden="true" />
        </button>
        <div v-if="!cards.length" class="empty mono">loading cards…</div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.task-cards {
  border-bottom: 1px solid var(--line);
  background: rgba(8, 8, 8, 0.55);
}
.wrap {
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.65rem 1.5rem 0.85rem;
}
.head {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.55rem;
}
.hint {
  font-size: 0.72rem;
  color: var(--text-3);
}
.hint.running {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--text-2);
}
.grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 0.45rem;
}
.card {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  min-height: 3.1rem;
  padding: 0.5rem 0.55rem;
  text-align: left;
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 7px;
  cursor: pointer;
  transition:
    background var(--dur) var(--ease),
    border-color var(--dur) var(--ease),
    opacity var(--dur) var(--ease);
}
.card:hover:not(:disabled) {
  background: var(--surface-2);
  border-color: var(--line-strong);
}
.card:disabled {
  cursor: not-allowed;
}
.card.dim {
  opacity: 0.45;
}
.card.running {
  border-color: rgba(74, 222, 128, 0.35);
  background: rgba(74, 222, 128, 0.06);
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
  font-size: 0.78rem;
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
  padding: 0.6rem 0;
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
