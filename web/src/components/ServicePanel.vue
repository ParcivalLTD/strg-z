<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Service } from '../api'
import { actions, board, rewindable } from '../timeline'
import ServiceGlyph from './ServiceGlyph.vue'

type Tab = Service | 'board'

const TABS: { id: Tab; label: string }[] = [
  { id: 'board', label: 'Board' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'gmail', label: 'Gmail' },
  { id: 'slack', label: 'Slack' },
  { id: 'github', label: 'GitHub' },
  { id: 'stripe', label: 'Stripe' },
]

const tab = ref<Tab>('board')

/** Map demo_* tools onto the service tab they stand in for when real wrappers aren't mounted. */
const DEMO_TOOLS: Partial<Record<Service, RegExp>> = {
  calendar: /demo_(create|rename|delete|get)_event/,
  gmail: /demo_(send_email|delete_draft|send_draft|send_correction|get_draft|get_sent)/,
  slack: /demo_(post_message|delete_message|get_message)/,
  stripe: /demo_(charge|cancel_payment|get_payment)/,
}

const serviceRows = computed(() => {
  if (tab.value === 'board') return []
  const demoRe = DEMO_TOOLS[tab.value]
  return actions.value
    .filter(
      (a) =>
        rewindable(a) &&
        (a.service === tab.value || (a.service === 'demo' && demoRe?.test(a.tool))),
    )
    .slice()
    .reverse()
})

const byColumn = computed(() => {
  const cols = board.value.columns.length ? board.value.columns : ['To do', 'Doing', 'Done']
  return cols.map((column) => ({
    column,
    cards: board.value.cards.filter((c) => c.column === column),
  }))
})
</script>

<template>
  <aside class="panel v-border" aria-label="Live services">
    <div class="tabs" role="tablist">
      <button
        v-for="t in TABS"
        :key="t.id"
        type="button"
        role="tab"
        class="tab"
        :class="{ active: tab === t.id }"
        :aria-selected="tab === t.id"
        @click="tab = t.id"
      >
        <ServiceGlyph :service="t.id === 'board' ? 'unknown' : t.id" />
        <span>{{ t.label }}</span>
      </button>
    </div>

    <div class="body" role="tabpanel">
      <template v-if="tab === 'board'">
        <div class="board-head">
          <span class="label">project board</span>
          <span class="pill mono">UNKNOWN TOOL · GROK INFERRED</span>
        </div>
        <div class="columns">
          <div v-for="col in byColumn" :key="col.column" class="column">
            <div class="col-label label">{{ col.column }}</div>
            <TransitionGroup name="chip" tag="div" class="chips">
              <div v-for="c in col.cards" :key="c.card_id" class="chip">
                {{ c.title }}
              </div>
            </TransitionGroup>
            <div v-if="!col.cards.length" class="col-empty">—</div>
          </div>
        </div>
      </template>

      <template v-else>
        <div class="board-head">
          <span class="label">{{ TABS.find((t) => t.id === tab)?.label }}</span>
          <span class="mono count">{{ serviceRows.length }} in effect</span>
        </div>
        <ul v-if="serviceRows.length" class="rows">
          <li v-for="a in serviceRows" :key="a.id" class="row">
            <span class="dot" :class="'c-' + a.colour" />
            <span class="row-title">{{ a.title }}</span>
            <span class="mono st">{{ a.status }}</span>
          </li>
        </ul>
        <p v-else class="empty">Nothing in effect. Watch the real {{ tab }} window, or run a task card.</p>
      </template>
    </div>
  </aside>
</template>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--surface);
  border-radius: var(--radius-card);
  overflow: hidden;
  box-shadow: none;
}
.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0;
  border-bottom: 1px solid var(--line);
  background: var(--bg);
}
.tab {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  height: 2rem;
  padding: 0 0.55rem;
  font-size: 0.68rem;
  font-weight: 500;
  color: var(--text-3);
  background: transparent;
  border: 0;
  border-right: 1px solid var(--line);
  cursor: pointer;
  box-shadow: none;
  transition:
    color var(--dur) var(--ease),
    background var(--dur) var(--ease);
}
.tab:hover {
  color: var(--text-2);
  background: var(--surface-2);
}
.tab.active {
  color: var(--text);
  background: var(--surface-2);
  box-shadow: inset 0 -1px 0 var(--text);
}
.body {
  flex: 1;
  min-height: 0;
  padding: 0.65rem 0.75rem 0.75rem;
  overflow: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--surface-3) transparent;
}
.board-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}
.pill {
  font-size: 0.58rem;
  letter-spacing: 0.04em;
  padding: 0.15rem 0.45rem;
  color: var(--red);
  background: var(--red-soft);
  border-radius: var(--radius-pill);
}
.count {
  font-size: 0.68rem;
  color: var(--text-3);
}
.columns {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.4rem;
}
.column {
  min-height: 4rem;
  padding: 0.35rem;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: var(--radius-inner);
}
.col-label {
  margin-bottom: 0.3rem;
}
.chips {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}
.chip {
  padding: 0.3rem 0.4rem;
  font-size: 0.72rem;
  font-weight: 500;
  line-height: 1.3;
  color: var(--text);
  background: var(--surface-2);
  border: 1px solid var(--line);
  border-radius: 5px;
  box-shadow: none;
}
.col-empty {
  font-size: 0.7rem;
  color: var(--text-3);
  padding: 0.2rem 0.1rem;
}
.rows {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}
.row {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.4rem;
  padding: 0.3rem 0.35rem;
  border: 1px solid var(--line);
  border-radius: 5px;
  background: var(--bg);
}
.row-title {
  font-size: 0.72rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.st {
  font-size: 0.64rem;
  color: var(--text-3);
}
.empty {
  margin: 0.35rem 0 0;
  font-size: 0.76rem;
  color: var(--text-3);
  line-height: 1.4;
}

.chip-enter-active,
.chip-leave-active {
  transition:
    opacity 220ms var(--ease),
    transform 220ms var(--ease);
}
.chip-enter-from,
.chip-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.chip-leave-active {
  position: absolute;
}
</style>
