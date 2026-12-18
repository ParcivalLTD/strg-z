<script setup lang="ts">
// Six task cards as keycaps. Press 1–6 or click; Grok runs the card through the proxy.
import { computed } from 'vue'
import { agentReady, agentRun, agentRunning, runCard, taskCards } from '../timeline'

const short = (t: string) => t.replace(/\s*\(.*\)\s*$/, '')
const cards = computed(() => taskCards.value ?? [])
const runningCard = computed(() => (agentRunning.value ? agentRun.value?.card ?? null : null))
const status = computed(() => {
  const r = agentRun.value
  if (!r) return ''
  if (r.state === 'failed') return 'Grok · failed'
  if (r.state === 'finished') return 'Grok · done'
  return r.tool ? `Grok · ${r.tool.replace(/^[a-z]+__/, '')}` : 'Grok · thinking'
})
</script>

<template>
  <div class="keys" role="group" aria-label="Task cards">
    <button
      v-for="c in cards"
      :key="c.n"
      type="button"
      class="key"
      :class="{ run: runningCard === c.n }"
      :disabled="agentRunning || !agentReady"
      :title="agentReady ? c.prompt : 'Agent not ready'"
      :aria-keyshortcuts="String(c.n)"
      @click="runCard(c.n)"
    >
      <span class="n mono">
        <span v-if="runningCard === c.n" class="spinner" aria-hidden="true" />
        <template v-else>{{ c.n }}</template>
      </span>
      <span class="t">{{ short(c.title) }}</span>
    </button>
    <span class="status mono" aria-live="polite">{{ status }}</span>
  </div>
</template>

<style scoped>
.keys {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex-wrap: wrap;
  min-width: 0;
}
.key {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  height: 2.25rem;
  padding: 0 0.8rem 0 0.3rem;
  font-size: 0.82rem;
  color: var(--text-2);
  background: transparent;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  cursor: pointer;
  transition:
    color var(--dur) var(--ease),
    border-color var(--dur) var(--ease),
    background var(--dur) var(--ease);
}
.key:hover:not(:disabled) {
  color: var(--text);
  border-color: var(--line-strong);
  background: var(--surface);
}
.key:disabled {
  cursor: default;
  opacity: 0.45;
}
.key.run {
  opacity: 1;
  color: var(--text);
  border-color: var(--line-strong);
  background: var(--surface);
}
.n {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.6rem;
  height: 1.6rem;
  font-size: 0.78rem;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line-strong);
  border-bottom-width: 2px;
  border-radius: 5px;
}
.t {
  white-space: nowrap;
}
.status {
  margin-left: 0.4rem;
  font-size: 0.75rem;
  color: var(--text-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 16rem;
}
</style>
