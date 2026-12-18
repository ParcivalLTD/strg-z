# Strg+Z für die Welt: web UI

Vue 3 + TypeScript + Vite. A live history of what the agent changed, on a timeline spine you drag back to
undo. Contract with the backend: [`../docs/api.md`](../docs/api.md).

```sh
pnpm install
pnpm dev        # http://localhost:5173, proxies /api to http://localhost:8000
pnpm build
```

URL flags (combine freely):

| flag | effect |
|---|---|
| `?mock=1` | in-browser fake backend with a simulated world; no server needed |
| `?dev=1` | dev toolbar: create demo actions (incl. board `card`), reset |
| `?stage=1` | projector mode: about 1.35x, times and details hidden |
| `?world=1` | second screen: live Calendar, Chat, Payments, Mail and Board tiles |

Below the history sit the **task buttons** (`GET /api/agent/cards` → `POST /api/agent/run`, progress from
SSE `agent` events). The mic button in the header starts a Mazed voice call.

Undo: hover a row and click its undo button (**Undo back to here**), or pull the handle down the spine and release. On the
handle, arrow keys move it, Enter or Space undoes, Esc cancels. `Ctrl+Z` / `Cmd+Z` undoes the newest
action in effect.

In mock mode the first calendar event after load or reset is "edited by a person", so undoing it raises
the conflict dialog.
