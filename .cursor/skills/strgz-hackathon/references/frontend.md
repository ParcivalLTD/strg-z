# Frontend: timeline, slider, second screen

Vue 3 + Vite + TypeScript in `web/`. There's no UI framework and no state library, on purpose: the whole
app fits in your head, and nothing gets loaded from the network at the venue.

## Map

| File | Role |
|---|---|
| `src/api.ts` | Typed client: REST calls, the SSE subscription with reconnect, URL modes |
| `src/mock.ts` | In-browser fake backend for `?mock=1` (same interface as `api.ts`) |
| `src/timeline.ts` | State: the journal rows, which are "in effect", undo-back-to-here ↔ `to_id`, toasts |
| `src/describe.ts` | Turns a row into the plain sentence and status word the list shows (no tool names or raw IDs) |
| `src/App.vue` | Layout, keyboard (`Ctrl/Cmd+Z`, `1`–`6` run task cards), the dev toolbar |
| `src/components/` | `History` (the list, row states, undo back to here, details), `TaskButtons`, `ConflictDialog`, `ConnectionBanner`, `ServiceGlyph`, `VoiceCallPanel`, `WorldGrid` |
| `src/style.css` | Design tokens and the global styles |
| `vite.config.ts` | `/api` proxy to `:8000`, set up so SSE isn't buffered |

## URL modes

| Query | Effect |
|---|---|
| `?mock=1` | No backend: the seeded fake world (for UI work and the hosted demo) |
| `?dev=1` | Dev toolbar: demo actions, reset |
| `?stage=1` | Projector scale (about 1.35×, fewer details per row) |
| `?world=1` | Second-screen world grid (brief F; doesn't exist until that lands) |

## The contract

`docs/api.md` is the source of truth. Rows upsert by `id` from SSE `action` events. On every SSE `hello`
the UI re-fetches `/api/actions` and corrects for the server clock, which keeps hold countdowns right. On
a conflict, the expected and actual states are in `verify.expected` and `verify.actual`. If a backend change
alters a field, update `docs/api.md`, `api.ts` and `mock.ts` in the same commit, or mock mode drifts away
from the real thing.

## Design

Every visual, copy and accessibility rule is in `references/design.md`. Read it before touching
anything a person sees.

## Check before calling a UI change done

```bash
cd web && pnpm build                     # type check + build
grep -rEl "googleapis|gstatic|unpkg|jsdelivr|cdn\." web/src web/index.html   # must print nothing
```

Then open `http://localhost:5173/?dev=1` against the running backend, trigger actions, drag to "before you
sat down", and check that the conflict dialog and `Ctrl+Z` behave. `?mock=1` alone is not enough, because
mock mode can't catch contract drift.

Use the `design` skill (Grok Build) for a second opinion, inside the rules in `references/design.md`.
