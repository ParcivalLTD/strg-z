<script setup lang="ts">
// "Try a task": six quiet buttons; the 1–6 key is a hint inside each, not a keycap.
import { computed } from 'vue'
import { agentReady, agentRun, agentRunning, runCard, taskCards } from '../timeline'

const short = (t: string) => t.replace(/\s*\(.*\)\s*$/, '')
const cards = computed(() => taskCards.value ?? [])
const runningCard = computed(() => (agentRunning.value ? agentRun.value?.card ?? null : null))
const status = computed(() => {
  const r = agentRun.value
  if (!r) return agentReady.value ? '' : 'Grok isn’t available right now'
  if (r.state === 'failed') return `Grok stopped${r.error ? `: ${r.error}` : ''}. Nothing else changed.`
  if (r.state === 'finished') return 'Grok finished'
  return 'Grok is working…'
})
</script>

<template>
  <div class="tasks">
    <div class="head">
      <span class="label">Try a task</span>
      <span class="status" role="status">{{ status }}</span>
    </div>
    <div class="buttons">
      <button
        v-for="c in cards"
        :key="c.n"
        type="button"
        class="btn task"
        :disabled="agentRunning || !agentReady"
        :title="c.prompt"
        :aria-keyshortcuts="String(c.n)"
        @click="runCard(c.n)"
      >
        <span v-if="runningCard === c.n" class="spinner" aria-hidden="true" />
        <span>{{ short(c.title) }}</span>
        <span class="key" aria-hidden="true">{{ c.n }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.tasks {
  display: grid;
  gap: 0.5rem;
  min-width: 0;
}
.head {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}
.status {
  font-size: 0.875rem;
  color: var(--text-2);
}
.buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.task {
  font-weight: 400;
}
.key {
  font-size: 0.8125rem;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
}
</style>
