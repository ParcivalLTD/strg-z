<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import type { Action, ConflictChoice } from '../api'

const props = defineProps<{ action: Action | null; busy: boolean }>()
const emit = defineEmits<{ choose: [choice: ConflictChoice]; close: [] }>()

const keepBtn = ref<HTMLButtonElement | null>(null)

watch(
  () => props.action?.id,
  async (id) => {
    if (id === undefined) return
    await nextTick()
    keepBtn.value?.focus()
  },
)

/** Render one side of the comparison; the backend may send an object or a string. */
function show(v: unknown): string | null {
  if (v === undefined || v === null) return null
  if (typeof v === 'string') return v
  if (typeof v === 'object' && !Array.isArray(v)) {
    return Object.entries(v as Record<string, unknown>)
      .map(([k, x]) => `${k}: ${typeof x === 'string' ? x : JSON.stringify(x)}`)
      .join('\n')
  }
  return JSON.stringify(v, null, 2)
}

const expected = computed(() => show(props.action?.verify?.expected ?? props.action?.result?.expected))
const actual = computed(() => show(props.action?.verify?.actual ?? props.action?.result?.actual))
const diff = computed(() => props.action?.verify?.diff ?? null)

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
}
// Esc works wherever focus is while the dialog is open, not only inside it.
watch(
  () => !!props.action,
  (isOpen) => (isOpen ? window.addEventListener('keydown', onKey) : window.removeEventListener('keydown', onKey)),
  { immediate: true },
)
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Transition name="dlg">
    <div v-if="action" class="backdrop" @click.self="emit('close')">
      <div class="dialog" role="alertdialog" aria-modal="true" aria-labelledby="conflict-q" aria-describedby="conflict-what">
        <span class="chip red">Changed by someone else</span>
        <h2 id="conflict-q" class="q">Someone changed this after Grok. Keep their change?</h2>
        <p id="conflict-what" class="what">{{ action.title }}</p>

        <div v-if="expected || actual" class="compare">
          <div class="side">
            <span class="label">Grok left it as</span>
            <pre>{{ expected ?? '—' }}</pre>
          </div>
          <span class="arrow" aria-hidden="true">→</span>
          <div class="side now">
            <span class="label">It is now</span>
            <pre>{{ actual ?? '—' }}</pre>
          </div>
        </div>
        <p v-if="diff" class="diff">{{ diff }}</p>

        <div class="buttons">
          <span class="esc"><span class="kbd">Esc</span> later</span>
          <button class="btn" :disabled="busy" @click="emit('choose', 'overwrite')">Overwrite</button>
          <button ref="keepBtn" class="btn primary" :disabled="busy" @click="emit('choose', 'keep')">
            Keep their change
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: grid;
  place-items: center;
  padding: 1.5rem;
  background: var(--scrim);
}
.dialog {
  width: min(34rem, 100%);
  padding: 1.75rem;
  background: var(--surface);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow);
}
.q {
  margin: 1rem 0 0;
  font-size: 1.375rem;
  font-weight: 500;
  line-height: 1.3;
}
.what {
  margin: 0.4rem 0 0;
  color: var(--text-2);
}
.compare {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: stretch;
  gap: 0.5rem;
  margin-top: 1.25rem;
}
.arrow {
  align-self: center;
  color: var(--text-2);
}
.side {
  min-width: 0;
  padding: 0.75rem 0.9rem;
  background: var(--surface-2);
  border-radius: var(--radius-inner);
}
.side.now {
  background: var(--red-bg);
}
pre {
  margin: 0.3rem 0 0;
  font-family: var(--font-sans);
  font-size: 0.875rem;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
}
.diff {
  margin: 0.75rem 0 0;
  font-size: 0.875rem;
  color: var(--red);
}
.buttons {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-top: 1.5rem;
}
.esc {
  margin-right: auto;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.8125rem;
  color: var(--text-2);
}

.dlg-enter-active,
.dlg-leave-active {
  transition: opacity var(--dur) var(--ease);
}
.dlg-enter-active .dialog,
.dlg-leave-active .dialog {
  transition: transform var(--dur) var(--ease);
}
.dlg-enter-from,
.dlg-leave-to {
  opacity: 0;
}
.dlg-enter-from .dialog,
.dlg-leave-to .dialog {
  transform: translateY(8px) scale(0.98);
}
@media (max-width: 520px) {
  .compare {
    grid-template-columns: 1fr;
  }
  .arrow {
    display: none;
  }
}
</style>
