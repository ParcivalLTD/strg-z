<script setup lang="ts">
import { computed } from 'vue'
import { api } from '../api'
import { agent, conn, inEffect } from '../timeline'
import VoiceCallPanel from './VoiceCallPanel.vue'

const connLabel = computed(() => ({ live: 'live', connecting: 'connecting', reconnecting: 'reconnecting' })[conn.value])
const colours = ['green', 'amber', 'red'] as const
</script>

<template>
  <header class="header">
    <div class="wrap">
      <div class="brand" aria-label="Strg+Z für die Welt">
        <span class="cap">Strg</span>
        <span class="cap z">Z</span>
        <span class="welt">für die Welt</span>
        <span v-if="api.mock" class="mock label">mock</span>
      </div>

      <div class="agent" v-if="agent">
        <span class="label">agent</span>
        <span class="mono agent-name">{{ agent }}</span>
      </div>

      <div class="right">
        <VoiceCallPanel />
        <div class="counts" title="Actions in effect, by undo class">
          <span class="label">in effect</span>
          <span v-for="c in colours" :key="c" class="count" :class="'c-' + c">
            <span class="dot" />
            <span class="mono n">{{ inEffect[c] }}</span>
          </span>
        </div>
        <div class="conn" :class="conn" :title="'Event stream: ' + connLabel">
          <span class="conn-dot" />
          <span class="label">{{ connLabel }}</span>
        </div>
      </div>
    </div>
  </header>
</template>

<style scoped>
.header {
  border-bottom: 1px solid var(--line);
  background: rgba(5, 5, 5, 0.6);
  backdrop-filter: blur(8px);
}
.wrap {
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.9rem 1.5rem;
  display: flex;
  align-items: center;
  gap: 2rem;
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  white-space: nowrap;
}
.cap {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 1.9rem;
  min-width: 1.9rem;
  padding: 0 0.55rem;
  font-family: var(--font-mono);
  font-size: 0.86rem;
  font-weight: 500;
  color: var(--text);
  background: #141414;
  border: 1px solid var(--line-strong);
  border-bottom: 3px solid rgba(255, 255, 255, 0.1);
  border-radius: 7px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
}
.welt {
  margin-left: 0.5rem;
  font-size: 1rem;
  font-weight: 500;
  letter-spacing: -0.01em;
  color: var(--text-2);
}
.mock {
  margin-left: 0.6rem;
  padding: 0.1rem 0.4rem;
  border: 1px solid var(--line-strong);
  border-radius: 4px;
  color: var(--amber);
}
.agent {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
  min-width: 0;
}
.agent-name {
  font-size: 0.82rem;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.right {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 1.75rem;
}
.counts {
  display: flex;
  align-items: center;
  gap: 0.9rem;
}
.count {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}
.count .n {
  font-size: 0.82rem;
  color: var(--text);
  min-width: 1ch;
}
.conn {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}
.conn-dot {
  position: relative;
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: var(--amber);
  animation: blink 1.2s ease-in-out infinite;
}
.conn.live .conn-dot {
  background: var(--green);
  animation: none;
  box-shadow: 0 0 0 3px var(--green-soft);
}
.conn.live .label {
  color: var(--text-2);
}
@keyframes blink {
  50% {
    opacity: 0.3;
  }
}
</style>
