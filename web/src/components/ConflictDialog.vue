<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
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
</script>

<template>
  <Transition name="dlg">
    <div v-if="action" class="backdrop" @keydown="onKey" @click.self="emit('close')">
      <div class="dialog v-border" role="alertdialog" aria-modal="true" aria-labelledby="conflict-q">
        <div class="accent" aria-hidden="true" />
        <div class="head">
          <span class="ring" />
          <span class="label">conflict · #{{ action.id }}</span>
        </div>
        <p class="what">{{ action.title }}</p>
        <h2 id="conflict-q" class="q">Someone changed this after the agent. Keep their change or overwrite it?</h2>

        <div v-if="expected || actual" class="compare">
          <div class="side">
            <span class="label">agent left it as</span>
            <pre class="mono">{{ expected ?? '—' }}</pre>
          </div>
          <div class="side now">
            <span class="label">it is now</span>
            <pre class="mono">{{ actual ?? '—' }}</pre>
          </div>
        </div>
        <p v-if="diff" class="diff mono">{{ diff }}</p>

        <div class="buttons">
          <span class="esc"><span class="kbd">Esc</span> decide later</span>
          <button class="btn ghost" :disabled="busy" @click="emit('choose', 'overwrite')">Overwrite</button>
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
  padding: 2rem;
  background: rgba(13, 13, 15, 0.72);
}
.dialog {
  position: relative;
  width: min(36rem, 100%);
  padding: 1.35rem 1.4rem 1.2rem;
  background: var(--surface);
  border-radius: var(--radius-card);
  box-shadow: none;
  overflow: hidden;
}
.accent {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  height: 1px;
  background: var(--amber);
}
.head {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}
.head .label {
  color: var(--amber);
}
.ring {
  width: 0.55rem;
  height: 0.55rem;
  border-radius: 50%;
  border: 1.5px solid var(--amber);
}
.what {
  margin: 0.85rem 0 0.2rem;
  font-size: 0.85rem;
  color: var(--text-2);
}
.q {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 500;
  line-height: 1.35;
  letter-spacing: -0.01em;
}
.compare {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.65rem;
  margin-top: 1rem;
}
.side {
  min-width: 0;
  padding: 0.65rem 0.75rem;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: var(--radius-inner);
}
.side.now {
  border-color: rgba(252, 187, 0, 0.35);
}
pre {
  margin: 0.35rem 0 0;
  font-size: 0.76rem;
  line-height: 1.5;
  color: var(--text);
  white-space: pre-wrap;
  word-break: break-word;
}
.diff {
  margin: 0.75rem 0 0;
  font-size: 0.76rem;
  color: var(--red);
}
.buttons {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin-top: 1.25rem;
}
.esc {
  margin-right: auto;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.74rem;
  color: var(--text-3);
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
  transform: translateY(6px);
}
</style>
