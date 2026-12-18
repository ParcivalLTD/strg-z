import { reactive } from 'vue'

/** Shared Mazed voice chrome state for the ASCII equalizer (no API coupling). */
export const voiceUi = reactive({
  live: false,
  speaking: false,
})
