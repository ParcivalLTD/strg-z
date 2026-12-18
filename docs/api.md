# Backend ↔ UI contract

Backend: FastAPI on `http://localhost:8000`. The Vite dev server proxies `/api` there.
MCP endpoint for agents: `http://localhost:8000/mcp` (Streamable HTTP; public via the tunnel).

## Tools the proxy adds for agents

Besides the mounted app tools, `/mcp` offers two tools of its own. Neither is logged as an action.

| tool | args | returns |
|---|---|---|
| `strgz_my_actions` | `limit` (default 20, max 50) | `{ "actions": [{ "id", "title", "service", "tool", "args", "status", "can_undo" }] }`: the calling agent's own rows, newest first. The agent is identified by the `X-Agent` header |
| `strgz_undo` | `action_id` | the Action after undo, plus `message`. Same conflict check and re-read as `/api/rewind`. Undoes only that row, and only if the calling agent made it (else a tool error). A verified undo gets the note "… caught its own mistake and undid this" |

## Action

One row in the append-only journal. The UI upserts by `id`.

```jsonc
{
  "id": 12,                         // increasing integer, timeline order
  "ts": "2026-12-18T12:31:04.123Z", // when the agent acted (UTC ISO)
  "agent": "grok-loop",             // grok-bot | grok-loop | mazed | manual | demo
  "service": "calendar",            // calendar | gmail | slack | github | stripe | demo | unknown (no hand-written undo: Grok infers one, or red)
  "tool": "calendar_create_event",
  "title": "Coffee with Anna, tomorrow 09:00",   // one-line human summary
  "args": { },
  "result": { },
  "colour": "green",                // undo class: green (fully undoable) | amber (undone, but someone noticed) | red (can only be compensated)
  "status": "done",                 // see below
  "undo": { "tool": "calendar_delete_event", "label": "Delete event, no notifications" },  // null if none
  "note": "Guests already got the invite",       // caveat shown under the chip, or null
  "verify": { "ok": true, "diff": null },        // set after a rewind re-read; diff is a short string when not ok;
                                                 // on "conflict" also "expected" (what the agent left) and "actual" (what is there now)
  "hold_until": null                // ISO time while status is "held" (e.g. email waiting in Drafts)
}
```

`status` values:

| status        | meaning                                                          | chip |
|---------------|------------------------------------------------------------------|------|
| `held`        | waiting (email in Drafts, payment authorised but not captured)   | outline + countdown from `hold_until` |
| `done`        | happened                                                         | solid |
| `pending`     | red action waiting for a human yes/no                            | pulsing |
| `blocked`     | human said no; never happened                                    | struck through, grey |
| `undoing`     | rewind in progress for this row                                  | spinner |
| `undone`      | undo ran and the re-read confirmed it                            | struck through, colour = green/amber |
| `compensated` | could not be undone; a correction was made instead (red)         | struck through red + note |
| `conflict`    | a person changed the object after the agent; waiting for a choice | yellow ring, opens dialog |
| `failed`      | undo ran but the re-read disagrees                               | red, shows `verify.diff` |

## REST

| method | path | body | returns |
|---|---|---|---|
| GET  | `/api/actions` | | `{ "actions": Action[], "now": iso }` |
| POST | `/api/rewind` | `{ "to_id": 7 }` | rewinds every row with `id > to_id` whose status is `done` or `held`, newest first. `to_id: 0` = everything. Returns `{ "results": Action[] }` |
| POST | `/api/conflict/{id}` | `{ "choice": "overwrite" \| "keep" }` | resolves a conflict row, returns Action |
| POST | `/api/confirm/{id}` | `{ "approve": true }` | answers a `pending` red action, returns Action |
| POST | `/api/demo/act` | `{ "kind": "event" \| "post" \| "payment" \| "email" \| "card" }` | creates an action on the in-memory demo service (works with no credentials); `card` adds a card on the project board, a tool with no hand-written undo |
| POST | `/api/reset` | | clears the journal, demo service and board; broadcasts `reset` |
| GET  | `/api/agent/cards` | | `{ "cards": [{ "n", "title", "prompt" }], "ready": bool }` from `docs/task-cards.md`; `ready` is true with `XAI_API_KEY` or with `STRGZ_USE_GROK_CLI=1` and a signed-in `grok` CLI |
| POST | `/api/agent/run` | `{ "card": 4 }` or `{ "text": "..." }`, optional `"wait": true` | Grok runs the card (or text) through the proxy as agent `grok-loop` (API key, or signed-in Grok CLI when `STRGZ_USE_GROK_CLI=1`). Returns `{ "run", "card", "state": "started", "text" }` at once, or with `wait` the finished run `{ ..., "state": "finished", "steps": [{ "tool", "args", "ok", "result" }], "reply" }`. On the CLI path, `steps` are rebuilt from journal rows for that run. 503 without `XAI_API_KEY` and without the CLI fallback |
| POST | `/api/voice/token` | | `{ "url", "token", "room": "strgz-demo" }` — signed LiveKit JWT for the Mazed call panel. 503 if LiveKit env is missing |
| GET  | `/api/board` | | `{ "columns": ["To do", "Doing", "Done"], "cards": [{ "card_id", "title", "column" }] }` live project board (unknown third-party tool). 404 if `STRGZ_BOARD=0` |

## Server-Sent Events: `GET /api/events`

| event | data |
|---|---|
| `action` | Action (insert or update; upsert by `id`) |
| `reset` | `{}` — clear the timeline |
| `rewind` | `{ "state": "started" \| "finished", "to_id": 7 }` |
| `agent` | `{ "run", "state": "started" \| "step" \| "finished" \| "failed", "card" }` plus `text` (started), `tool`, `ok` (step), `reply` (finished), `error` (failed) |
| `board` | `{ "columns": [...], "cards": [...] }` — same shape as `GET /api/board`; pushed on every board mutation (create/move/archive/delete) including undos |
| `hello` | `{ "now": iso }` sent on connect |

## Slider semantics

The slider has one stop per action plus stop 0 ("before you sat down"). Its position is the number of
actions still in effect. Dragging to stop `k` and releasing calls `POST /api/rewind { "to_id": actions[k-1].id }`
(`to_id: 0` for stop 0). Rewound rows stay visible, struck through, so the judge sees what was undone.
`Ctrl+Z` undoes the newest action still in effect.
