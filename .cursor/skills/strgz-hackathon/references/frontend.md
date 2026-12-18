# Frontend: timeline, slider, second screen

Vue 3 + Vite + TypeScript in `web/`. There's no UI framework and no state library, on purpose: the whole
app fits in your head, and nothing gets loaded from the network at the venue.

## Map

| File | Role |
|---|---|
| `src/api.ts` | Typed client: REST calls, the SSE subscription with reconnect, URL modes |
| `src/mock.ts` | In-browser fake backend for `?mock=1` (same interface as `api.ts`) |
| `src/timeline.ts` | Slider maths: the stop ↔ `to_id` mapping, which rows are "in effect" |
| `src/App.vue` | Layout, keyboard (`Ctrl/Cmd+Z`, `1`–`6` run task cards), the dev toolbar |
| `src/components/` | `Tape` (clips + playhead, the rewind slider), `TaskKeys`, `Inspector`, `ConflictDialog`, `ServiceGlyph`, `VoiceCallPanel`, `WorldGrid` |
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

## The look: Grok / Cursor

Restraint. Mostly black, hairline borders, one sans and one mono, and status colours used as dots, rings
and text, never as big fills. It should look like a tool made by people who build developer tools.

Use the tokens in `style.css` instead of new literal values:

| Token | Value | Use |
|---|---|---|
| `--bg` / `--surface` / `--surface-2` | `#050505` / `#0f0f0f` / `#161616` | Canvas, panels, raised |
| `--line` / `--line-strong` | white at 8% / 14% | 1px borders |
| `--text` / `--text-2` / `--text-3` | `#ededed` / `#a1a1a1` / `#6b6b6b` | Primary, secondary, tertiary |
| `--green` / `--amber` / `--red` | `#4ade80` / `#fbbf24` / `#f87171` | Undo class: dots, rings, labels |
| `--*-soft` | colour at 14% | Faint backgrounds behind badges only |
| `--font-sans` / `--font-mono` | Geist Sans / Geist Mono | Mono for times, tool names, labels |
| `--dur` / `--ease` | 200ms / `cubic-bezier(0.2,0.7,0.2,1)` | All transitions |
| `--radius` | 8px | Cards, buttons |

Rules, with the reason for each:

- **No external requests.** That means no CDN, no Google Fonts and no remote images. Venue Wi-Fi is
  unreliable, and the fonts are already bundled through `@fontsource`.
- **No emoji and no icon library.** `ServiceGlyph` draws simple monochrome glyphs.
- **Motion stays between 150 and 250 ms** and respects `prefers-reduced-motion`. During the rewind, the
  row-by-row change *is* the show, so don't hide it behind long animations.
- **Small labels are uppercase mono with letter-spacing.** Keyboard hints use keycaps.
- **Struck-through rows stay visible** (`undone`, `compensated`, `blocked`), because judges need to see
  what was undone.

## Audit before calling the UI ready

A short pass, because a judge notices these within seconds:

- Colours and spacing come from the tokens, with no stray hex values in components.
- Contrast is at least 4.5:1 for text and 3:1 for large text and controls. `--text-3` on `--bg` is only for
  minor labels.
- Focus rings are visible. Everything clickable is a real `<button>` or `<a>`, and the slider works with
  the keyboard.
- The empty, loading, error and "backend unreachable" states all look intentional, never a blank screen.
- Nothing scrolls sideways at 1280×720, 1440×900 or 1920×1080.

## Projector and second screen

- Test `?stage=1` at 1920×1080 on the real projector at 19:30. Check that nothing scrolls horizontally
  and the slider handle is big enough to grab.
- Second screen: the real apps in a grid (Calendar, recipient inbox or Mailpit at `:8025`, Slack, the
  GitHub sandbox, Stripe test dashboard). Brief F's `?world=1` is only for services that run on the demo
  world.

## Check before calling a UI change done

```bash
cd web && pnpm build                     # type check + build
grep -rEl "googleapis|gstatic|unpkg|jsdelivr|cdn\." web/src web/index.html   # must print nothing
```

Then open `http://localhost:5173/?dev=1` against the running backend, trigger actions, drag to "before you
sat down", and check that the conflict dialog and `Ctrl+Z` behave. `?mock=1` alone is not enough, because
mock mode can't catch contract drift.

Use the `design` skill (Grok Build) for a second opinion on
polish, but keep its suggestions inside the tokens above.
