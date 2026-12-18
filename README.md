# Strg+Z für die Welt

Undo for AI agents acting in real apps. Every tool call goes through a proxy that logs it, holds what
can't be taken back, and can rewind everything newest-first, re-reading each service to prove the undo
worked. If a person changed something after the agent, it stops and asks instead of overwriting them.

Built at the Grok Build Hackathon Vienna, 18 Dec 2026. Plan and timeline: [PLAN.md](PLAN.md).
UI ↔ backend contract: [docs/api.md](docs/api.md).

## Run

```bash
cp .env.example .env        # then fill it in
cd backend && uv sync && cd ..
cd web && pnpm install && cd ..
scripts/dev.sh              # API :8000, UI :5173, MCP :8000/mcp
```

Without any credentials the in-memory demo service works: open `http://localhost:5173/?dev=1` and use the
demo buttons, or point any MCP client at `http://localhost:8000/mcp`.

With `XAI_API_KEY` set, Grok runs the six [task cards](docs/task-cards.md) through the proxy:

```bash
cd backend && uv run python -m strgz.agent --all     # or --card 4, or "any task in words"
```

## Layout

```
backend/strgz/
  engine.py        undo middleware, rewind, verify, conflict check, holds, ask-first
  effects.py       the contract a service wrapper implements (EffectSpec, UndoPlan, Call)
  journal.py       SQLite action log + event bus
  server.py        FastAPI: /api/* for the UI, /mcp for agents
  agent.py         Grok agent loop: an MCP client that runs the task cards (CLI + /api/agent/run)
  infer.py         undo for unknown tools: Grok picks a read + reverse call, the re-read proves it
  services/demo.py in-memory world; template for the real wrappers
  thirdparty/      in-memory project board with no hand-written undo (exercises infer.py)
backend/voice/     Mazed Percept-1 LiveKit worker (`python -m voice.agent dev`)
docs/task-cards.md the six cards the judge picks from
web/               Vue 3 + Vite timeline, slider, and Mazed call panel
scripts/           dev, tunnel, reset, google_auth, install_mazed
```

Voice (Mazed challenge): `scripts/install_mazed.sh`, fill `MAZED_API_KEY` + `LIVEKIT_*`, run the FastAPI
server, then `cd backend && uv run python -m voice.agent dev`. The UI button **Talk to Strg+Z (Mazed)**
joins LiveKit room `strgz-demo` via `POST /api/voice/token`.

## Adding a service

Copy `services/demo.py`: tools on a `FastMCP` server, an `EFFECTS` entry per world-changing tool that
returns an `UndoPlan` (undo call, read call, expected state after undo, colour), `READS` for read-only tools,
and `configured()` checking its env vars. Add the module name to `SERVICES` in `server.py`.

## How it was built

Built solo in the six-hour window (12:00–18:00). Which tool built which part:

| Part | Built with |
|---|---|
| Plan, API contract, core engine (`engine.py`, `effects.py`, `journal.py`, `server.py`), demo service, tests, scripts | Claude Code, 12:00–12:40 |
| Timeline + slider UI (`web/`) | Claude Code subagent, in parallel with the core |
| Service wrappers: Calendar, Slack, GitHub, Stripe | Grok Build parallel agents — _fill in: agents, branches, commits_ |
| Grok agent loop + task cards | Grok Build — _fill in_ |
| Mazed Percept-1 voice agent + call panel | Grok Build — _fill in_ |
| Unknown-tool undo inference | Grok Build — _fill in_ |

_Fill in before submitting: how the Grok Build agents were split, what each was told, what you changed by
hand, and a screenshot of the agents window._

## Tests

```bash
cd backend && uv run pytest -q && uv run ruff check strgz tests
```

The model is scripted in the default tests. `tests/test_live_grok.py` runs all six cards against real Grok
and rewinds everything; it is skipped without `XAI_API_KEY`.
