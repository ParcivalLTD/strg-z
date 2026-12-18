<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { flags } from '../api'
import { voiceUi } from '../voiceUi'

const props = defineProps<{
  /** Actions currently in effect (rewindable). */
  live: number
  /** Preview target while scrubbing; null = show live only. */
  preview: number | null
}>()
const emit = defineEmits<{ reset: [] }>()

const DIGITS: Record<string, string[]> = {
  '0': [
    ' .@@@. ',
    '@#####@',
    '@#   #@',
    '@#   #@',
    '@#   #@',
    '@#####@',
    ' .@@@. ',
  ],
  '1': [
    '  .@.  ',
    ' .##@  ',
    '   #@  ',
    '   #@  ',
    '   #@  ',
    ' .###. ',
    ' ##### ',
  ],
  '2': [
    ' .@@@. ',
    '@#####@',
    '     #@',
    ' .@@@. ',
    '@#     ',
    '@#####@',
    ' ##### ',
  ],
  '3': [
    ' .@@@. ',
    '@#####@',
    '     #@',
    '  @@@. ',
    '     #@',
    '@#####@',
    ' .@@@. ',
  ],
  '4': [
    '@#   #@',
    '@#   #@',
    '@#####@',
    '  #### ',
    '     #@',
    '     #@',
    '     #@',
  ],
  '5': [
    ' ##### ',
    '@#####@',
    '@#     ',
    '@####. ',
    '     #@',
    '@#####@',
    ' .@@@. ',
  ],
  '6': [
    ' .@@@. ',
    '@#####@',
    '@#     ',
    '@####. ',
    '@#   #@',
    '@#####@',
    ' .@@@. ',
  ],
  '7': [
    ' ##### ',
    '@#####@',
    '    .#@',
    '   .#@ ',
    '  .#@  ',
    ' .#@   ',
    ' #@    ',
  ],
  '8': [
    ' .@@@. ',
    '@#####@',
    '@#   #@',
    ' .@@@. ',
    '@#   #@',
    '@#####@',
    ' .@@@. ',
  ],
  '9': [
    ' .@@@. ',
    '@#####@',
    '@#   #@',
    ' .####@',
    '     #@',
    '@#####@',
    ' .@@@. ',
  ],
}

const BARS = ['▁▃▅▇▅▃▁', '▃▅▇█▇▅▃', '▅▇█▇▅▃▁', '▇▅▃▁▃▅▇', '▅▃▁▃▅▇█', '▃▁▃▅▇▅▃']

const shown = computed(() => (props.preview !== null ? props.preview : props.live))
const padded = computed(() => String(Math.max(0, Math.min(99, shown.value))).padStart(2, '0'))
const matrix = computed(() => {
  const a = DIGITS[padded.value[0]] ?? DIGITS['0']
  const b = DIGITS[padded.value[1]] ?? DIGITS['0']
  return a.map((row, i) => `${row}  ${b[i]}`)
})

const scrubbing = computed(() => props.preview !== null && props.preview !== props.live)
const footerStrong = computed(() => {
  if (scrubbing.value) return `${String(props.live).padStart(2, '0')} → ${padded.value}`
  return `${padded.value} actions live.`
})
const footerMuted = computed(() => {
  if (scrubbing.value) return 'Release to rewind.'
  return shown.value === 0 ? 'Clean slate.' : 'Scrub back to zero.'
})

const barIdx = ref(0)
let barTimer: ReturnType<typeof setInterval> | undefined
watch(
  () => voiceUi.live && voiceUi.speaking,
  (on) => {
    clearInterval(barTimer)
    if (!on) return
    barTimer = setInterval(() => {
      barIdx.value = (barIdx.value + 1) % BARS.length
    }, 140)
  },
  { immediate: true },
)
onBeforeUnmount(() => clearInterval(barTimer))
</script>

<template>
  <section class="ascii-card v-border" aria-label="Actions in effect">
    <pre class="matrix mono" aria-hidden="true">{{ matrix.join('\n') }}</pre>
    <div
      v-if="voiceUi.live"
      class="eq mono"
      :class="{ on: voiceUi.speaking }"
      aria-hidden="true"
    >
      {{ voiceUi.speaking ? BARS[barIdx] : '▁▁▁▁▁▁▁' }}
    </div>
    <div class="foot">
      <p class="copy">
        <strong>{{ footerStrong }}</strong>
        <span>{{ footerMuted }}</span>
      </p>
      <button v-if="flags.dev" type="button" class="btn small ghost" @click="emit('reset')">Reset</button>
    </div>
  </section>
</template>

<style scoped>
.ascii-card {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  padding: 0.85rem 0.9rem 0.75rem;
  background: var(--surface);
  border-radius: var(--radius-card);
  overflow: hidden;
}
.matrix {
  margin: 0;
  font-size: 0.72rem;
  line-height: 1.05;
  letter-spacing: 0.02em;
  color: var(--text);
  text-align: center;
  user-select: none;
}
.eq {
  text-align: center;
  font-size: 0.85rem;
  letter-spacing: 0.08em;
  color: var(--text-3);
  min-height: 1.1em;
}
.eq.on {
  color: var(--green);
}
.foot {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding-top: 0.35rem;
  border-top: 1px solid var(--line);
}
.copy {
  margin: 0;
  flex: 1;
  min-width: 0;
  font-size: 0.78rem;
  line-height: 1.35;
}
.copy strong {
  display: block;
  font-weight: 500;
  color: var(--text);
}
.copy span {
  color: var(--text-2);
}
:root.stage .matrix {
  font-size: 0.85rem;
}
</style>
