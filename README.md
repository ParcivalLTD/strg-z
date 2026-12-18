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

## Layout

```
backend/strgz/
  engine.py        undo middleware, rewind, verify, conflict check, holds, ask-first
  effects.py       the contract a service wrapper implements (EffectSpec, UndoPlan, Call)
  journal.py       SQLite action log + event bus
  server.py        FastAPI: /api/* for the UI, /mcp for agents
  services/demo.py in-memory world; template for the real wrappers
web/               Vue 3 + Vite timeline and slider
scripts/           dev, tunnel, reset, google_auth
```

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
