<script setup lang="ts">
// Calm one-line banner when the proxy stream drops or /api/health fails. No alerts, no console spam.
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api, checkHealth, flags } from '../api'
import { conn } from '../timeline'

const healthOk = ref(true)
let probeTimer: ReturnType<typeof setTimeout> | undefined
let attempt = 0
let stopped = false

const show = computed(() => {
  if (flags.mock) return false
  if (conn.value === 'reconnecting') return true
  if (conn.value === 'live' && !healthOk.value) return true
  // After the first live session, a stuck "connecting" means the stream never came back.
  if (conn.value === 'connecting' && attempt > 0) return true
  return false
})

function schedule(ms: number) {
  clearTimeout(probeTimer)
  if (stopped) return
  probeTimer = setTimeout(probe, ms)
}

async function probe() {
  if (stopped || flags.mock) return
  const ok = await checkHealth()
  healthOk.value = ok
  if (ok) {
    attempt = 0
    // Keep a slow heartbeat so a silent backend death still surfaces.
    schedule(8000)
    return
  }
  attempt++
  schedule(Math.min(4000, 400 * 2 ** attempt))
}

watch(conn, (s) => {
  if (s === 'live') {
    healthOk.value = true
    attempt = 0
    schedule(8000)
  } else if (s === 'reconnecting') {
    // SSE already backs off; probe sooner so the banner can clear when health returns first.
    schedule(600)
  }
})

onMounted(() => {
  if (!api.mock) schedule(2500)
})
onBeforeUnmount(() => {
  stopped = true
  clearTimeout(probeTimer)
})
</script>

<template>
  <Transition name="banner">
    <div v-if="show" class="banner" role="status" aria-live="polite">
      <span class="spinner" aria-hidden="true" />
      Can’t reach the Strg+Z server. Retrying…
    </div>
  </Transition>
</template>

<style scoped>
.banner {
  position: fixed;
  top: 0.75rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 40;
  display: inline-flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.5rem 1rem;
  font-size: 0.875rem;
  white-space: nowrap;
  color: var(--on-primary);
  background: var(--primary);
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow);
}
.banner .spinner {
  border-color: var(--on-primary-dim);
  border-top-color: var(--on-primary);
}
.banner-enter-active,
.banner-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.banner-enter-from,
.banner-leave-to {
  opacity: 0;
  transform: translate(-50%, -4px);
}
</style>
