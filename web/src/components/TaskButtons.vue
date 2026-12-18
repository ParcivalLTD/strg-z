<script setup lang="ts">
// "Try a task": a dock of pill buttons. The number is the card's key (1–9), shown as a small badge, not a keycap.
import { computed } from 'vue'
import { agentReady, agentRun, agentRunning, runCard, taskCards } from '../timeline'

const short = (t: string) => t.replace(/\s*\(.*\)\s*$/, '')
const cards = computed(() => taskCards.value ?? [])
const runningCard = computed(() => (agentRunning.value ? agentRun.value?.card ?? null : null))
const status = computed(() => {
  const r = agentRun.value
  if (!r) return agentReady.value ? '' : 'Grok isn’t available right now'
  if (r.state === 'failed') return `Grok stopped${r.error ? `: ${r.error}` : ''}. Nothing else changed.`
  if (r.state === 'finished') return ''
  return 'Grok is working…'
})
const failed = computed(() => agentRun.value?.state === 'failed')
</script>

<template>
  <div class="tasks">
    <p class="status" :class="{ show: status, failed }" role="status">{{ status }}</p>
    <div class="buttons" role="group" aria-label="Try a task">
      <button
        v-for="c in cards"
        :key="c.n"
        type="button"
        class="btn task"
        :class="{ running: runningCard === c.n }"
        :disabled="agentRunning || !agentReady"
        :title="c.prompt"
        :aria-keyshortcuts="String(c.n)"
        @click="runCard(c.n)"
      >
        <span class="key" aria-hidden="true">
          <span v-if="runningCard === c.n" class="spinner" />
          <template v-else>{{ c.n }}</template>
        </span>
        <span>{{ short(c.title) }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.tasks {
  position: relative;
  min-width: 0;
}
.status {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 0.75rem);
  margin: 0;
  max-width: min(40rem, calc(100vw - 2rem));
  padding: 0.4rem 0.9rem;
  font-size: 0.875rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: var(--text);
  background: var(--surface-2);
  border-radius: var(--radius-pill);
  opacity: 0;
  transform: translate(-50%, 4px);
  pointer-events: none;
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.status.show {
  opacity: 1;
  transform: translate(-50%, 0);
}
.status.failed {
  color: var(--red);
  background: var(--red-bg);
}
.buttons {
  display: flex;
  gap: 0.15rem;
  overflow-x: auto;
  scrollbar-width: none;
}
.task {
  flex: none;
  gap: 0.5rem;
  height: 2.375rem;
  padding: 0 0.85rem 0 0.35rem;
  font-size: 0.875rem;
  font-weight: 400;
  border-color: transparent;
  background: transparent;
}
.task:hover:not(:disabled) {
  background: var(--surface-2);
  border-color: transparent;
}
.task.running {
  background: var(--surface-2);
}
.task:disabled:not(.running) {
  opacity: 0.35;
}
.task.running:disabled {
  opacity: 1;
}
.key {
  display: grid;
  place-items: center;
  width: 1.625rem;
  height: 1.625rem;
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--text);
  border: 1px solid var(--line-strong);
  border-radius: 50%;
  font-variant-numeric: tabular-nums;
}
.task:hover:not(:disabled) .key {
  color: var(--on-primary);
  background: var(--primary);
  border-color: var(--primary);
}
.key .spinner {
  width: 0.75rem;
  height: 0.75rem;
}
</style>
