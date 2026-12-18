# Strg+Z für die Welt: web UI

Vue 3 + TypeScript + Vite. Live timeline of the agent's actions and the rewind slider.
Contract with the backend: `../docs/api.md`.

```sh
pnpm install
pnpm dev        # http://localhost:5173, proxies /api to http://localhost:8000
pnpm build
```

URL flags (combine freely):

| flag | effect |
|---|---|
| `?mock=1` | in-browser fake backend, seeded with 5 actions; no server needed |
| `?dev=1` | dev toolbar: create demo actions (incl. board `card`), reset |
| `?stage=1` | projector mode: 1.35x scale, fewer details per row |

The header sits above a **task cards** bar (`GET /api/agent/cards` → `POST /api/agent/run`, spinner from
SSE `agent` events) and a compact **service panel** with Calendar / Gmail / Slack / GitHub / Stripe /
Board tabs. The Board tab is live from `GET /api/board` + SSE `board` updates.

Keys: `Ctrl+Z` / `Cmd+Z` undoes the newest action in effect. On the slider handle, arrows move,
Enter (or a short pause) rewinds, Esc cancels.

In mock mode the first calendar event after load or reset is "edited by a person", so rewinding it
raises the conflict dialog.
