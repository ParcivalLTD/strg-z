<script setup lang="ts">
import { computed } from 'vue'
import { api, flags, params } from '../api'
import { agent, conn } from '../timeline'
import VoiceCallPanel from './VoiceCallPanel.vue'

const connLabel = computed(() => ({ live: 'LIVE', connecting: 'CONNECTING', reconnecting: 'RECONNECTING' })[conn.value])

const worldHref = computed(() => {
  const q = new URLSearchParams(params.toString())
  q.set('world', '1')
  q.delete('stage')
  const s = q.toString()
  return s ? `?${s}` : '?world=1'
})

const stageHref = computed(() => {
  const q = new URLSearchParams(params.toString())
  q.delete('world')
  if (flags.stage) q.delete('stage')
  else q.set('stage', '1')
  const s = q.toString()
  return s ? `?${s}` : '?'
})

const consoleHref = computed(() => {
  const q = new URLSearchParams(params.toString())
  q.delete('world')
  const s = q.toString()
  return s ? `?${s}` : '?'
})
</script>

<template>
  <header class="header">
    <div class="wrap">
      <div class="left">
        <a class="brand" :href="consoleHref" aria-label="Strg+Z">
          <span class="emblem" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
              <rect x="1.5" y="1.5" width="15" height="15" rx="2" stroke="currentColor" stroke-width="1.25" />
              <path d="M5 9h8M9 5v8" stroke="currentColor" stroke-width="1.25" />
            </svg>
          </span>
          <span class="wordmark mono">STRG+Z</span>
        </a>
        <span v-if="api.mock" class="mock label">mock</span>
        <div class="conn" :class="conn" :title="'Event stream: ' + connLabel">
          <span class="conn-dot" />
          <span class="conn-label mono">{{ connLabel }}</span>
        </div>
        <span v-if="agent" class="agent mono" :title="agent">{{ agent }}</span>
      </div>

      <nav v-if="!flags.stage" class="nav" aria-label="Views">
        <a class="nav-link" :href="consoleHref">Console</a>
        <a class="nav-link" :href="worldHref">World</a>
        <a class="nav-link" :href="stageHref">{{ flags.stage ? 'Exit stage' : 'Stage' }}</a>
      </nav>

      <div class="right">
        <VoiceCallPanel />
      </div>
    </div>
  </header>
</template>

<style scoped>
.header {
  height: 52px;
  border-bottom: 1px solid var(--line);
  background: var(--bg);
}
.wrap {
  max-width: var(--page);
  margin: 0 auto;
  height: 100%;
  padding: 0 1.25rem;
  display: flex;
  align-items: center;
  gap: 1.25rem;
}
.left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  color: var(--text);
  text-decoration: none;
}
.emblem {
  display: grid;
  place-items: center;
  width: 1.55rem;
  height: 1.55rem;
  color: var(--text);
}
.wordmark {
  font-size: 0.82rem;
  font-weight: 500;
  letter-spacing: 0.04em;
}
.mock {
  padding: 0.08rem 0.4rem;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-pill);
  color: var(--amber);
}
.conn {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}
.conn-dot {
  width: 0.4rem;
  height: 0.4rem;
  border-radius: 50%;
  background: var(--amber);
  animation: blink 1.2s ease-in-out infinite;
}
.conn.live .conn-dot {
  background: var(--green);
  animation: none;
}
.conn-label {
  font-size: 0.62rem;
  letter-spacing: 0.08em;
  color: var(--text-3);
}
.conn.live .conn-label {
  color: var(--text-2);
}
.agent {
  max-width: 10rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.7rem;
  color: var(--text-3);
}
.nav {
  display: flex;
  align-items: center;
  gap: 1.1rem;
  margin-left: 0.5rem;
}
.nav-link {
  font-size: 0.875rem;
  color: var(--text-2);
  text-decoration: none;
  transition: color var(--dur) var(--ease);
}
.nav-link:hover {
  color: var(--text);
}
.right {
  margin-left: auto;
  display: flex;
  align-items: center;
  min-width: 0;
}
@keyframes blink {
  50% {
    opacity: 0.3;
  }
}
:root.stage .nav,
:root.stage .agent {
  display: none;
}
</style>
