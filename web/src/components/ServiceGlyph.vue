<script setup lang="ts">
// Monochrome 16px glyphs for each service; strokes use currentColor.
defineProps<{ service: string }>()
</script>

<template>
  <svg class="glyph" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <template v-if="service === 'calendar'">
      <rect x="2.5" y="3.5" width="11" height="10" rx="1.5" />
      <path d="M2.5 6.5h11M5.5 2v3M10.5 2v3" />
    </template>
    <template v-else-if="service === 'gmail'">
      <rect x="2" y="3.5" width="12" height="9" rx="1.5" />
      <path d="M2.5 4.5 8 9l5.5-4.5" />
    </template>
    <template v-else-if="service === 'slack'">
      <path d="M6 2.5 4.8 13.5M11.2 2.5 10 13.5M2.5 6h11M2.2 10.2h11" />
    </template>
    <template v-else-if="service === 'github'">
      <circle cx="5" cy="4" r="1.6" />
      <circle cx="5" cy="12" r="1.6" />
      <circle cx="11" cy="6" r="1.6" />
      <path d="M5 5.6v4.8M11 7.6c0 2-2 2.4-4.6 3.4" />
    </template>
    <template v-else-if="service === 'stripe'">
      <rect x="1.8" y="3.5" width="12.4" height="9" rx="1.5" />
      <path d="M1.8 6.5h12.4M4.5 10h2.5" />
    </template>
    <template v-else-if="service === 'board'">
      <rect x="2" y="2.5" width="12" height="11" rx="1.5" />
      <path d="M6 2.5v11M10 2.5v11M3.6 5h1M7.6 5h1M7.6 7.4h1M11.6 5h1" />
    </template>
    <template v-else-if="service === 'undo'">
      <path d="M5.5 3.5 2.5 6.5l3 3" />
      <path d="M2.5 6.5h6.75a3.75 3.75 0 0 1 0 7.5H7" />
    </template>
    <template v-else-if="service === 'mic'">
      <rect x="6" y="2" width="4" height="7.5" rx="2" />
      <path d="M3.5 8a4.5 4.5 0 0 0 9 0M8 12.5V14" />
    </template>
    <template v-else-if="service === 'screen'">
      <rect x="2" y="3" width="12" height="8" rx="1.5" />
      <path d="M6 14h4M8 11v3" />
    </template>
    <template v-else-if="service === 'check'">
      <path d="m3.5 8.5 3 3 6-7" />
    </template>
    <template v-else-if="service === 'demo'">
      <path d="M8 2.5 13.5 8 8 13.5 2.5 8Z" />
    </template>
    <template v-else>
      <circle cx="8" cy="8" r="5.5" stroke-dasharray="2 2" />
      <path d="M6.6 6.6a1.5 1.5 0 1 1 2 1.4c-.4.2-.6.5-.6.9M8 11v.01" />
    </template>
  </svg>
</template>

<style scoped>
.glyph {
  width: var(--glyph, 1rem);
  height: var(--glyph, 1rem);
  flex: none;
}
</style>
