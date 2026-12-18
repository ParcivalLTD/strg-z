<script setup lang="ts">
// One clip's details, only while a clip is selected: what it did, how it comes back, proof.
import { computed } from 'vue'
import type { Action } from '../api'
import ServiceGlyph from './ServiceGlyph.vue'

const props = defineProps<{ action: Action | null; busy: boolean }>()
const emit = defineEmits<{ close: []; confirm: [approve: boolean]; conflict: [] }>()

const colourWord = { green: 'clean undo', amber: 'undo leaves a trace', red: 'correction only' } as const
const glyph = computed(() => (props.action?.tool.startsWith('board_') ? 'board' : String(props.action?.service)))
const proof = computed(() => {
  const v = props.action?.verify
  if (!v) return null
  return v.ok ? 're-read matches' : v.diff ?? 'mismatch'
})
</script>

<template>
  <Transition name="insp">
    <div v-if="action" class="insp" role="region" aria-label="Action details">
      <ServiceGlyph :service="glyph" />
      <div class="body">
        <div class="line">
          <span class="title">{{ action.title }}</span>
          <span class="tool mono">{{ action.tool }}</span>
          <span class="who mono">{{ action.agent }}</span>
        </div>
        <div class="line sub">
          <span class="cls" :class="action.colour"><span class="pip" />{{ colourWord[action.colour] }}</span>
          <span v-if="action.undo" class="mono">↶ {{ action.undo.label }}</span>
          <span v-if="action.note" class="note">{{ action.note }}</span>
          <span v-if="proof" class="mono" :class="{ bad: !action.verify?.ok }">{{ proof }}</span>
        </div>
      </div>
      <div class="acts">
        <template v-if="action.status === 'pending'">
          <button type="button" class="btn small primary" :disabled="busy" @click="emit('confirm', true)">Allow</button>
          <button type="button" class="btn small ghost" :disabled="busy" @click="emit('confirm', false)">Block</button>
        </template>
        <button v-if="action.status === 'conflict'" type="button" class="btn small primary" @click="emit('conflict')">
          Resolve
        </button>
        <button type="button" class="x" aria-label="Close details" @click="emit('close')">×</button>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.insp {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 0.7rem 0.9rem;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-card);
  color: var(--text-2);
  min-width: 0;
}
.body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}
.line {
  display: flex;
  align-items: baseline;
  gap: 0.85rem;
  min-width: 0;
  white-space: nowrap;
}
.title {
  color: var(--text);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tool,
.who,
.sub {
  font-size: 0.75rem;
}
.who {
  color: var(--text-2);
}
.note {
  overflow: hidden;
  text-overflow: ellipsis;
}
.cls {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}
.pip {
  width: 0.45rem;
  height: 0.45rem;
  border-radius: 50%;
  background: currentColor;
}
.cls.green {
  color: var(--green);
}
.cls.amber {
  color: var(--amber);
}
.cls.red {
  color: var(--red);
}
.bad {
  color: var(--red);
}
.acts {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex: none;
}
.x {
  width: 1.8rem;
  height: 1.8rem;
  border: 0;
  background: transparent;
  color: var(--text-2);
  font-size: 1.1rem;
  cursor: pointer;
  border-radius: var(--radius);
}
.x:hover {
  color: var(--text);
  background: var(--surface-2);
}
.insp-enter-active,
.insp-leave-active {
  transition:
    opacity var(--dur) var(--ease),
    transform var(--dur) var(--ease);
}
.insp-enter-from,
.insp-leave-to {
  opacity: 0;
  transform: translateY(4px);
}
</style>
