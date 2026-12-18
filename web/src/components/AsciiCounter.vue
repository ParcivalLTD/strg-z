<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { flags } from '../api'
import { voiceUi } from '../voiceUi'

const props = defineProps<{
  live: number
  preview: number | null
}>()
const emit = defineEmits<{ reset: [] }>()

// Fine-density 13-row shaded character matrices inspired by cursoraustria.com's iconic "300" tile.
const DIGITS: Record<string, string[]> = {
  '0': [
    '    ..::::::::..    ',
    '  .::--======--::.  ',
    ' .:-===++++++===-:. ',
    ' :-==++##**##++==-: ',
    '.:-=++#*:  :*#++=-:.',
    '.:-=++#:    :#++=-:.',
    '.:-=++#:    :#++=-:.',
    '.:-=++#:    :#++=-:.',
    '.:-=++#*:  :*#++=-:.',
    ' :-==++##**##++==-: ',
    ' .:-===++++++===-:. ',
    '  .::--======--::.  ',
    '    ..::::::::..    ',
  ],
  '1': [
    '       .::::.       ',
    '     .:--===:.      ',
    '   .:-==++++=:.     ',
    '  .:-=++#**++=:.    ',
    '   ..:::*#*++=:.    ',
    '        :*#++=:.    ',
    '        :*#++=:.    ',
    '        :*#++=:.    ',
    '        :*#++=:.    ',
    '     .:-*#+++=-:.   ',
    '   .:--===++++==:.  ',
    '  .::---========::. ',
    '  ..::::::::::::..  ',
  ],
  '2': [
    '   ..::::::::::..   ',
    ' .::--========--::. ',
    '.:-===++++++++===-:.',
    ':-=++##******##++=-:',
    '.::..      .:*#++=-:',
    '          .:*#++=-:.',
    '       ..:=+#*+=-:. ',
    '    ..:-=+*#*=-:.   ',
    '  .:-=++*#+=-:.     ',
    ' :-=++*#=-:.....    ',
    '.:-==++++++++++++-:.',
    '.::---==========--:.',
    ' ..::::::::::::::.. ',
  ],
  '3': [
    '   ..::::::::::..   ',
    ' .::--========--::. ',
    '.:-===++++++++===-:.',
    ':-=++##******##++=-:',
    ' ....      .:*#++=-:',
    '     ..:::--=+*+=-:.',
    '     .:-====++*+=-:.',
    '     ..:::--=+*+=-:.',
    ' ....      .:*#++=-:',
    ':-=++##******##++=-:',
    '.:-===++++++++===-:.',
    ' .::--========--::. ',
    '   ..::::::::::..   ',
  ],
  '4': [
    '         ..::::.    ',
    '       .::--===-.   ',
    '     .:-==++++=-.   ',
    '    :-=++#*++==-    ',
    '  .:-=++#*::+==-    ',
    ' :-=++#*:. :+==-    ',
    ':-=++#*....:+==-:.  ',
    ':-=++##########+=-:.',
    '.:-===++++++++++=-:.',
    ' ..:::::::+*+==--:. ',
    '          :*#++=-.  ',
    '          :*#++=-.  ',
    '          ..::::.   ',
  ],
  '5': [
    '  ..::::::::::::..  ',
    ' .::--==========::. ',
    '.:-===++++++++++=-:.',
    '.:-=++#*::::::::..  ',
    '.:-=++#*:..         ',
    '.:-=++#####***+=-:. ',
    '.:-===+++++++++==-: ',
    '  ....     .:*#++=-:',
    '           .:*#++=-:',
    ':-=++#*:::.:*#++=-:.',
    '.:-===++++++++===-:.',
    ' .::--========--::. ',
    '   ..::::::::::..   ',
  ],
  '6': [
    '    ..::::::::..    ',
    '  .::--======--::.  ',
    ' .:-===++++++===-:. ',
    '.:-=++#*:::::...    ',
    '.:-=++#*:           ',
    '.:-=++#####**++=-:. ',
    '.:-=++#*++++++*+=-:.',
    '.:-=++#:    .:*#++=:',
    '.:-=++#*:  .:*#++=-:',
    ' :-==++##**##++==-: ',
    ' .:-===++++++===-:. ',
    '  .::--======--::.  ',
    '    ..::::::::..    ',
  ],
  '7': [
    '  ..::::::::::::..  ',
    ' .::--==========::. ',
    '.:-===++++++++++=-:.',
    '.:-=++********#++=-:',
    '   ....... .:*#++=-:',
    '          .:*#++=-:.',
    '         .:*#++=-:. ',
    '        .:*#++=-:.  ',
    '       .:*#++=-:.   ',
    '      .:*#++=-:.    ',
    '     .:*#++=-:.     ',
    '     .:*#++=-.      ',
    '      ..::::.       ',
  ],
  '8': [
    '    ..::::::::..    ',
    '  .::--======--::.  ',
    ' .:-===++++++===-:. ',
    ' :-=++##****##++=-: ',
    ' :-=++#:    :#++=-: ',
    '  .:-=+##**##+=-:.  ',
    '  .:-=+##**##+=-:.  ',
    ' :-=++#:    :#++=-: ',
    ' :-=++#*:  :*#++=-: ',
    ' :-==++##**##++==-: ',
    ' .:-===++++++===-:. ',
    '  .::--======--::.  ',
    '    ..::::::::..    ',
  ],
  '9': [
    '    ..::::::::..    ',
    '  .::--======--::.  ',
    ' .:-===++++++===-:. ',
    ' :-==++##**##++==-: ',
    '.:-=++#*:  :*#++=-:.',
    '.:-=++#:    :#++=-:.',
    ' :-=++#*++++*#++=-:.',
    ' .:-==++#####++=-:. ',
    '    .....:::*#++=-:.',
    '          .:*#++=-:.',
    ' .:-===++++++===-:. ',
    '  .::--======--::.  ',
    '    ..::::::::..    ',
  ],
}

const BARS = [
  '· ▁ ▃ ▆ █ ▆ ▃ ▁ ·',
  '· ▃ ▆ █ ▆ ▃ ▁ ▃ ·',
  '· ▆ █ ▆ ▃ ▁ ▃ ▆ ·',
  '· ▃ ▆ ▃ ▁ ▃ ▆ █ ·',
  '· ▁ ▃ ▁ ▃ ▆ █ ▆ ·',
  '· ▃ ▁ ▃ ▆ █ ▆ ▃ ·',
]

const shown = computed(() => (props.preview !== null ? props.preview : props.live))
const padded = computed(() => String(Math.max(0, Math.min(99, shown.value))).padStart(2, '0'))
const matrix = computed(() => {
  const a = DIGITS[padded.value[0]] ?? DIGITS['0']
  const b = DIGITS[padded.value[1]] ?? DIGITS['0']
  return a.map((row, i) => `${row}  ${b[i]}`)
})

const scrubbing = computed(() => props.preview !== null && props.preview !== props.live)
const footerStrong = computed(() => {
  if (scrubbing.value) return `${String(props.live).padStart(2, '0')} → ${padded.value}.`
  if (shown.value === 0) return '00 actions live.'
  return `${padded.value} action${shown.value === 1 ? '' : 's'} live.`
})
const footerMuted = computed(() => {
  if (scrubbing.value) return 'Release slider to rewind.'
  return shown.value === 0 ? 'World untouched.' : 'Scrub back to zero anytime.'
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
    }, 130)
  },
  { immediate: true },
)
onBeforeUnmount(() => clearInterval(barTimer))
</script>

<template>
  <section class="ascii-card v-border" aria-label="Actions in effect">
    <div class="stage-art">
      <pre class="matrix mono" :class="{ scrubbing }" aria-hidden="true">{{ matrix.join('\n') }}</pre>
      <div v-if="voiceUi.live" class="eq mono" :class="{ on: voiceUi.speaking }" aria-hidden="true">
        {{ voiceUi.speaking ? BARS[barIdx] : '· ▁ ▁ ▁ ▁ ▁ ▁ ▁ ·' }}
      </div>
    </div>

    <div class="foot">
      <p class="copy">
        <strong>{{ footerStrong }}</strong>
        <span> {{ footerMuted }}</span>
      </p>
      <button v-if="flags.dev" type="button" class="btn small ghost" @click="emit('reset')">Reset</button>
    </div>
  </section>
</template>

<style scoped>
.ascii-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 1.5rem 1.25rem 1.15rem;
  background:
    radial-gradient(80% 70% at 50% 35%, rgba(237, 237, 237, 0.045), transparent 72%),
    var(--surface);
  border-radius: var(--radius-card);
  overflow: hidden;
  flex: none;
}
.stage-art {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 0.75rem 0 1.25rem;
  gap: 0.75rem;
}
.matrix {
  margin: 0;
  font-size: 7.4px;
  line-height: 1.08;
  letter-spacing: 0.04em;
  color: rgba(237, 237, 237, 0.88);
  text-align: center;
  user-select: none;
  transition: color var(--dur) var(--ease);
}
.matrix.scrubbing {
  color: var(--green);
}
.eq {
  text-align: center;
  font-size: 0.78rem;
  letter-spacing: 0.1em;
  color: var(--text-3);
}
.eq.on {
  color: var(--green);
}
.foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--line);
}
.copy {
  margin: 0;
  font-size: 0.92rem;
  line-height: 1.35;
  letter-spacing: -0.01em;
}
.copy strong {
  font-weight: 500;
  color: var(--text);
}
.copy span {
  margin-left: 0.35em;
  color: var(--text-2);
}
:root.stage .stage-art {
  padding: 0.35rem 0 0.6rem;
}
:root.stage .matrix {
  font-size: 6.8px;
}
</style>
