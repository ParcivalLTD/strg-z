# Backend: engine, wrappers, agent loop, inference, voice

## How a call flows

```
agent (Grok loop, Grok Bot, voice) ──MCP──▶ /mcp ──▶ UndoMiddleware (engine.py)
   ├─ read tool?            → pass through, not logged
   ├─ known effect (EFFECTS) → [read_before] → call → UndoPlan → re-read `after` → journal row
   ├─ unknown tool           → infer.py asks Grok for a read + reverse call, the proxy verifies
   └─ confirm=True           → row `pending` until a human approves (UI or voice), else `blocked`
UI ◀─SSE /api/events── journal.py (SQLite + bus) ◀── every row change
slider ──POST /api/rewind──▶ engine.rewind: newest first; conflict check, undo, re-read, compare
```

## File map (`backend/strgz/`)

| File | Role |
|---|---|
| `engine.py` | Middleware, rewind, verification, conflict check, holds, ask-first. The guarantees live here |
| `effects.py` | The contract every wrapper implements: `EffectSpec`, `UndoPlan`, `Call`, `ABSENT` |
| `journal.py` | SQLite action log and the SSE bus |
| `server.py` | FastAPI app: `/api/*` for the UI, `/mcp` for agents, `SERVICES` list, demo kinds |
| `config.py` | Every `.env` setting |
| `agent.py` | Grok tool-calling loop over `/mcp` (agent name `grok-loop`), reads `docs/task-cards.md` |
| `infer.py` | Undo inference for unknown tools (Grok proposes, the proxy checks) |
| `services/*.py` | One wrapper per service: calendar, gmail, mailpit, slack, github, stripe_, demo |
| `thirdparty/board.py` | In-memory project board with no undo code: the stand-in for a third-party MCP server |

## Adding or changing a service wrapper

Copy the shape of `services/demo.py` (in-memory, easiest to read) or the real wrapper closest to the new
service. A wrapper module exposes:

- `mcp`: a `FastMCP` server with forward, undo and read tools, all named locally (`delete_event`). The
  proxy adds the namespace (`calendar_delete_event`).
- `EFFECTS`: `{tool: EffectSpec}` for every tool that changes the world. `EffectSpec.plan(args, result,
  before)` returns an `UndoPlan`: title, colour, undo `Call`, undo label, read `Call`, `expect` (state
  after undo), note, `hold`/`release`, `compensating`. Use `read_before` for updates (the snapshot to restore),
  `on_release` for holds, `confirm=True` for red actions with no hold.
- `READS`: read-only tools. They pass through unlogged.
- `configured()`: true only when its credentials are in `.env`, so the server mounts it.
- Add the module name to `SERVICES` in `server.py`. A trailing underscore (`stripe_`) avoids a clash with the
  library name, and the namespace drops it.

Undo-side tools (delete, cancel, send_draft) belong in neither `EFFECTS` nor `READS`. The engine calls
them without middleware, and an agent calling one directly is logged as honest red.

### Read tools decide whether undo "worked"

Verification and the conflict check compare read results with `==`. So a read tool must return a
**normalised dict**: only stable fields, with no `updated` timestamps, etags or counters that change by
themselves, and `{"exists": False}` (`ABSENT`) once the object is gone. One volatile field makes every undo
look `failed` and every rewind a false conflict. This is the most common wrapper bug.

### Colours

- **Green**: fully undone, nobody noticed.
- **Amber**: undone, but someone saw it (guests got an invite, a captured charge got refunded).
- **Red**: can only be compensated (a sent email gets a correction).

The colour is set in the plan in code, never by a model.

### Service gotchas (from the undo table in PLAN.md)

- **Calendar:** delete with `sendUpdates=none` (no guests) or `all` (guests, amber). Updates patch the
  snapshot fields back.
- **Gmail:** the hold is the proxy's draft; release sends it, and the undo after release is trash plus
  correction (red). `mailpit` gives the same lifecycle locally and only mounts when Gmail isn't configured.
- **Slack:** a bot can delete only its own messages. Reading a message back needs `channels:history` (plus
  `groups:history` for private channels) next to `chat:write`, and the bot must be in the channel.
- **GitHub:** rewind moves branch refs with `force: true`, so only ever point it at the sandbox repo.
  Deleting an issue needs the admin token; without it, undo closes the issue (amber).
- **Stripe:** test mode only, `capture_method=manual`; undo before capture is cancel (green), after capture
  a refund (amber).

## Unknown tools (`infer.py`)

Grok answers two questions around a call to a tool the proxy has never seen: which read-only tool shows
the state this call changes (read twice, it must be stable), and which call reverses it. The proxy trusts
only `readOnlyHint` from the server, checks that the read actually shows the change, and on rewind demands
that the re-read equals the snapshot exactly. A wrong guess ends `failed` and red; it can never look
verified. `thirdparty/board.py` is the demo target (`/api/demo/act` with kind `card`, task card 6).

## Agent loop (`agent.py`)

```bash
cd backend
uv run python -m strgz.agent --list
uv run python -m strgz.agent --card 4        # the multi-step card
uv run python -m strgz.agent --all
uv run python -m strgz.agent "Post in #team that lunch is at 12:30"
```

The UI starts runs through `POST /api/agent/run` (`{"card": n}` or `{"text": ...}`) and receives `agent`
SSE events. It needs `XAI_API_KEY`. Without one, `STRGZ_USE_GROK_CLI=1` falls back to the local `grok`
CLI. Task cards live in `docs/task-cards.md`.

## Mazed voice (brief E, still open)

Percept-1 joins a **LiveKit room** as a participant (`livekit-plugins-mazed` 0.1.0, a private-beta wheel
from percept.mazed.ai, which needs `livekit-agents~=1.8`). Tools are `@function_tool` functions in our
process: `run_task`, `list_recent`, `rewind`, `confirm`, each calling the local backend over HTTP.

**Mazed's docs require `LIVEKIT_URL` to be publicly reachable, not localhost.** A local LiveKit container
on `ws://localhost:7880` is fine for a quick wiring test, but Percept-1 can't join it. Use LiveKit Cloud
(free) for the real thing. A cloudflared tunnel won't carry WebRTC media, so it's no substitute. Ask the
Mazed booth early if the session refuses to start.

## Tests

```bash
cd backend && uv run pytest -q && uv run ruff check strgz tests
```

- Wrapper tests run offline against an in-memory fake of the service API.
- Live tests run only when the real key is set, and are skipped otherwise.
- The engine's guarantees (newest-first order, verify, conflict, hold, release, compensate) are pinned in
  `tests/test_engine.py`. If one fails, the change is wrong, not the test.

## Run

```bash
scripts/dev.sh                     # API :8000, UI :5173, MCP :8000/mcp
curl -s localhost:8000/api/health  # which services mounted
```

A service missing from `services` in the health output means its `configured()` returned false: check
`.env` and `secrets/`.
