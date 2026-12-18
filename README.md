# Strg+Z für die Welt

Undo for AI agents acting in real apps.

[![Strg+Z rewinding an agent's work across Slack, Calendar, Gmail, Stripe and a project board](docs/assets/strgz-launch-film.gif)](docs/assets/strgz-launch-film.mp4?raw=true)

**▶ [Watch the full launch film](docs/assets/strgz-launch-film.mp4?raw=true)** (1:55, narrated)

[Architecture](#architecture) · [Run it](#run-it) · [How it was built](#how-it-was-built) ·
[Task cards](docs/task-cards.md) · [API contract](docs/api.md)

## The problem

Nobody gives an agent their real inbox, calendar or payment keys, because a wrong action cannot be taken
back. Existing "agent rewind" tools restore systems they already protect; they do not undo an invite,
a Slack post, a GitHub push or a Stripe authorisation in someone else's app. Strg+Z sits in front of any
agent as an MCP proxy: every tool call is logged, held when it would be irreversible, and undoable with a
re-read that proves the undo worked.

## What it does

- **Undo back to here, newest first:** a plain history of what the agent changed, on a timeline spine.
  Drag the handle down the spine, or hover a row, to undo it and everything newer in reverse order, each
  step checked in the real app ([`History.vue`](web/src/components/History.vue)). `Ctrl+Z` undoes the
  newest action.
- **Verified undo:** after every undo the engine re-reads the object; an unverified undo never shows as
  `undone` ([`engine.py`](backend/strgz/engine.py)).
- **Conflict check:** if a person changed the object after the agent, the undo stops and asks: keep their
  change or overwrite it ([`ConflictDialog.vue`](web/src/components/ConflictDialog.vue)).
- **Holds and ask-first:** email waits as a draft; Stripe authorises with manual capture; red actions
  need a human yes before they run.
- **The agent undoes its own mistakes:** undo is also a tool for the agent. `strgz_my_actions` lists what
  it did, `strgz_undo` takes back one of its own actions with the same conflict check and re-read. Tell it
  "wrong client: that was Apex, not Acme" (task card 7) and it finds its Acme actions, undoes them and
  redoes them for Apex. It cannot touch a person's or another agent's actions
  ([`engine.py`](backend/strgz/engine.py) `undo_own`, [`test_self_undo.py`](backend/tests/test_self_undo.py)).
- **Undo for unknown tools:** when no hand-written undo exists, Grok proposes a read + reverse call and the
  re-read proves it ([`infer.py`](backend/strgz/infer.py), exercised by the project board in
  [`thirdparty/board.py`](backend/strgz/thirdparty/board.py)).
- **Mazed voice and camera:** speak tasks and undos; the agent asks aloud before red actions
  ([`backend/voice/`](backend/voice/), [`VoiceCallPanel.vue`](web/src/components/VoiceCallPanel.vue)).

## Architecture

```mermaid
flowchart LR
    A[Agents: Grok loop · Mazed voice · any MCP client] -->|MCP| P[Strg+Z proxy /mcp]
    P -. strgz_my_actions · strgz_undo .-> A
    P --> E[Undo engine: plan · hold · ask first]
    E --> J[(Journal SQLite)]
    E --> S[Wrappers: Calendar · Gmail · Slack · GitHub · Stripe]
    E -. unknown tool .-> I[Grok infers read + reverse, re-read proves it]
    J -->|SSE| U[History UI: timeline spine]
    U -->|undo back to here| E
```

Proxy and API: [`server.py`](backend/strgz/server.py). Engine: [`engine.py`](backend/strgz/engine.py).
Wrappers: [`services/`](backend/strgz/services/). Inference: [`infer.py`](backend/strgz/infer.py).
Voice worker: [`backend/voice/`](backend/voice/). UI ↔ backend contract: [`docs/api.md`](docs/api.md).

## Real vs simulated

| Real (demo sandboxes) | Simulated |
|---|---|
| Google Calendar and Gmail on the demo Google accounts | In-memory demo world (`STRGZ_DEMO`, [`services/demo.py`](backend/strgz/services/demo.py)) |
| Slack in the demo workspace | Project board standing in for a third-party tool with no hand-written undo ([`thirdparty/board.py`](backend/strgz/thirdparty/board.py)) |
| GitHub on a sandbox repo (undo force-moves branches) | In-browser mock UI (`?mock=1`): no backend, no secrets |
| Stripe in **test mode** only (`sk_test_…`; live keys refused) | |

Mailpit (`:8025`) is a local real SMTP inbox, used when Google OAuth is not configured.

## Scoring

| Criterion | Weight | Proof in this repo |
|---|---|---|
| Agent capability | 30% | Grok runs the seven [task cards](docs/task-cards.md) through `/mcp` ([`agent.py`](backend/strgz/agent.py), [PR #2](https://github.com/ParcivalLTD/strg-z/pull/2)); in card 7 it fixes its own wrong-client mistake by listing and undoing its own actions ([PR #16](https://github.com/ParcivalLTD/strg-z/pull/16)); Mazed voice tools call the same API ([PR #3](https://github.com/ParcivalLTD/strg-z/pull/3)); unknown-tool undo via [`infer.py`](backend/strgz/infer.py) |
| Usefulness & impact | 25% | Real Calendar, Gmail/Mailpit, Slack, GitHub and Stripe test-mode wrappers in one undo history; holds keep mail and charges from going out until release |
| Use of Grok Build | 15% | Built with **Grok Build & Cursor** parallel cloud and local agents across workstreams A–K: contract briefs in [`docs/briefs/`](docs/briefs/), a shared skill in [`.cursor/skills/strgz-hackathon`](.cursor/skills/strgz-hackathon), PRs #1–#16 merged after verification gates. See [How it was built](#how-it-was-built) |
| Creativity | 15% | Holds and ask-first make "irreversible" actions reversible; inferred undo for tools with no `EFFECTS` entry; a conflict check that refuses to overwrite a person; an agent that can undo only its own actions |
| Demo & pitch | 15% | Plain-language History UI with a draggable timeline spine ([PR #14](https://github.com/ParcivalLTD/strg-z/pull/14)), live second-screen World Grid (`?world=1`, PR #8, [PR #12](https://github.com/ParcivalLTD/strg-z/pull/12)), clickable task buttons ([PR #4](https://github.com/ParcivalLTD/strg-z/pull/4)), Mazed call panel, one-command [`demo_reset.sh`](scripts/demo_reset.sh) ([PR #7](https://github.com/ParcivalLTD/strg-z/pull/7)), Remotion launch film in [`video/`](video/) ([PR #15](https://github.com/ParcivalLTD/strg-z/pull/15)) |

## Run it

Needs Python with [`uv`](https://docs.astral.sh/uv/) and Node with `pnpm`.

**Fastest look, no backend and no keys:**

```bash
cd web && pnpm install && pnpm dev
```

Then open `http://localhost:5173/?mock=1`: the whole History UI with a simulated world in the browser.

**Full stack:**

```bash
cp .env.example .env        # fill in the services you want live; empty keys leave the demo world only
(cd backend && uv sync) && (cd web && pnpm install)
scripts/dev.sh              # API :8000, UI :5173, MCP :8000/mcp
```

Point any MCP client at `http://localhost:8000/mcp`. URL modes for the UI at `http://localhost:5173/`:

| Query | Effect |
|---|---|
| `?dev=1` | Demo buttons and in-memory world tools |
| `?world=1` | Live second-screen World Grid (Calendar with a human-edit button, Chat, Payments, Mail, Board) |
| `?stage=1` | Projector layout: larger type, fewer details per row |
| `?mock=1` | Everything in the browser with a simulated world (no backend) |

**Grok agent:** with `XAI_API_KEY`, or `STRGZ_USE_GROK_CLI=1` and a signed-in `grok` CLI, run the cards:

```bash
cd backend && uv run python -m strgz.agent --all     # or --card 4, or free text
```

**Voice (Mazed):** `scripts/install_mazed.sh`, set `MAZED_API_KEY` and `LIVEKIT_*`, start the API, then
`cd backend && uv run python -m voice.agent dev`. The mic button in the UI header joins LiveKit room
`strgz-demo` via `POST /api/voice/token`.

**Reset between demos:** `scripts/demo_reset.sh`.

## Tests

```bash
cd backend && uv run pytest -q && uv run ruff check strgz tests
cd web && pnpm build
```

The model is scripted in the default tests. `tests/test_live_grok.py` runs every card against real Grok
and undoes everything; it is skipped without `XAI_API_KEY`. The Stripe live test is skipped without a
test-mode key.

## How it was built

Built at the Grok Build Hackathon Vienna, 18 Dec 2026, with **Cursor & Grok Build** parallel cloud agents
(PRs #1–#16):

![Grok Build parallel cloud agents](docs/assets/grok-build-agents.png)

### Workstreams

| Workstream | Brief | PR | What landed | Verified by (brief gate) |
|---|---|---|---|---|
| Core + contract | — | — (main) | Undo engine, journal, FastAPI `/api` + `/mcp`, demo service, scripts, [`docs/api.md`](docs/api.md) | `pytest` + `ruff` on engine tests |
| Timeline UI | — | merge `ui-timeline` | Live action timeline, scrubber, conflict dialog | UI build; contract for conflict expected/actual |
| A Calendar / Gmail / Mailpit | [A](docs/briefs/A-calendar-gmail.md) | — (commit on main) | Google Calendar, Gmail draft hold, Mailpit fallback | [`test_calendar_gmail.py`](backend/tests/test_calendar_gmail.py); `pytest` + `ruff` |
| B Slack / GitHub | [B](docs/briefs/B-slack-github.md) | — (commit on main) | Slack post/edit undo; GitHub sandbox branch/file undo | [`test_slack_github.py`](backend/tests/test_slack_github.py); `pytest` + `ruff` |
| C Stripe | [C](docs/briefs/C-stripe.md) | [#1](https://github.com/ParcivalLTD/strg-z/pull/1) | Manual-capture PaymentIntent; cancel/refund verified by re-read | [`test_stripe.py`](backend/tests/test_stripe.py); live test-mode gate |
| D Agent + infer | [D](docs/briefs/D-agent-loop-and-infer.md) | [#2](https://github.com/ParcivalLTD/strg-z/pull/2) | Grok loop, task cards, unknown-tool undo inference | [`test_agent.py`](backend/tests/test_agent.py), [`test_infer.py`](backend/tests/test_infer.py) |
| E Mazed voice | [E](docs/briefs/E-mazed-voice.md) | [#3](https://github.com/ParcivalLTD/strg-z/pull/3) | Percept-1 LiveKit worker, token API, call panel | [`test_voice.py`](backend/tests/test_voice.py); `pnpm build` |
| F Judge UI (wave 1) | [F](docs/briefs/F-world-grid.md) | [#4](https://github.com/ParcivalLTD/strg-z/pull/4) | Clickable task cards bar, live Board panel | `pnpm build`; board API tests |
| I Live test fixes | [I](docs/briefs/I-live-test-fixes.md) | [#5](https://github.com/ParcivalLTD/strg-z/pull/5) | Grok CLI inference cwd fix, `grok-loop` agent header, journal steps | `pytest` + `ruff` + live Grok CLI board undo |
| H Judge README | [H](docs/briefs/H-readme-for-judges.md) | [#6](https://github.com/ParcivalLTD/strg-z/pull/6) | Architecture diagram, rubric table, git-grounded build log | Secret audit + preflight |
| G Demo hardening | [G](docs/briefs/G-demo-hardening.md) | [#7](https://github.com/ParcivalLTD/strg-z/pull/7) | [`demo_reset.sh`](scripts/demo_reset.sh), [`test_demo_path.py`](backend/tests/test_demo_path.py), `ConnectionBanner`, stage readability | `pytest` + `pnpm build` + live reset check |
| F World Grid (wave 2) | [F](docs/briefs/F-world-grid.md) | #8 (merged locally) | Live second-screen `?world=1` grid + human-edit conflict button | [`test_world.py`](backend/tests/test_world.py); `pnpm build` |
| J Frontend restyle | — | [#9](https://github.com/ParcivalLTD/strg-z/pull/9) | Dark design tokens and visual polish (since replaced by the light History UI) | `pnpm build`; `1920×1080` + `?stage=1` check |
| K Trusted agent loop | [K](docs/briefs/K-agent-loop-tools-and-trust.md) | [#10](https://github.com/ParcivalLTD/strg-z/pull/10) | CLI agent run from a trusted folder with the proxy's tools only | Live backend run across all task cards |
| Tape UI + World Board | — | [#11](https://github.com/ParcivalLTD/strg-z/pull/11), [#12](https://github.com/ParcivalLTD/strg-z/pull/12) | Tape playhead UI (since replaced) + unknown Board tile in `?world=1` | `pnpm build`; live stack |
| Design guidelines + History UI | — | [#13](https://github.com/ParcivalLTD/strg-z/pull/13), [#14](https://github.com/ParcivalLTD/strg-z/pull/14) | Researched [`design.md`](.cursor/skills/strgz-hackathon/references/design.md), light plain-language History list, then a black-on-white redesign with a draggable timeline spine | `pnpm build`; mock, live, stage and phone checks |
| Agent self-undo | — | [#16](https://github.com/ParcivalLTD/strg-z/pull/16) | `strgz_my_actions` / `strgz_undo` tools, task card 7 | [`test_self_undo.py`](backend/tests/test_self_undo.py) |
| Launch film | — | [#15](https://github.com/ParcivalLTD/strg-z/pull/15) | Remotion workspace for the 2-min film ([`video/`](video/)) | Render ≤ 120 s, audio levelled |

`git log --merges` shows PRs #1–#16 plus `ui-timeline`.

### How the work was split

1. **Contract first:** [`docs/api.md`](docs/api.md) and the core engine on main, so every wrapper and the UI
   shared one shape for actions, colours, holds, conflicts and SSE.
2. **Parallel briefs:** [`docs/briefs/`](docs/briefs/), each with owned files so agents did not collide.
3. **Shared project skill:** every agent loaded [`.cursor/skills/strgz-hackathon`](.cursor/skills/strgz-hackathon)
   (demo rules, never mock core undo, secrets stay out of git).
4. **PRs after tests:** each PR merged once its brief gate passed; A and B landed as agent commits on main
   with the same `pytest` + `ruff` gate.

The day's plan, priorities and cut order are in [`PLAN.md`](PLAN.md).

### Humans vs agents

| Who | What (from the log) |
|---|---|
| Human (Julian) | Architecture, API contract, brief specs (`docs/briefs/`), `.cursor/skills/strgz-hackathon`, live service wiring, merge integration, demo rehearsal |
| Grok Build & Cursor agents | Core engine and History UI, wrappers A–C, agent loop and inference (D, I, K), Mazed voice (E), task cards and World Grid (F), demo hardening (G), judge README (H), UI iterations, agent self-undo, launch film workspace |

Where the log does not say who did a line of work, it is left out.

### One hard problem

No standalone `XAI_API_KEY` on the laptop, so the agent loop and unknown-tool inference had to run on the
signed-in Grok Build CLI instead. Commit [`2fa1c3a`](https://github.com/ParcivalLTD/strg-z/commit/2fa1c3a)
wired `STRGZ_USE_GROK_CLI` so `agent.py` and `infer.py` call `grok -p …` headlessly when the API key is
empty, and fixed Stripe `automatic_payment_methods` so test-mode charges confirm without redirects.

## Layout

```
backend/strgz/
  engine.py        undo middleware, undo-back-to-here, verify, conflict check, holds, ask-first
  effects.py       the contract a service wrapper implements (EffectSpec, UndoPlan, Call)
  journal.py       SQLite action log + event bus
  server.py        FastAPI: /api/* for the UI, /mcp for agents
  agent.py         Grok agent loop: MCP client that runs the task cards (CLI + /api/agent/run)
  infer.py         undo for unknown tools: Grok picks a read + reverse call; re-read proves it
  services/        Calendar, Gmail, Mailpit, Slack, GitHub, Stripe, demo
  thirdparty/      in-memory project board with no hand-written undo (exercises infer.py)
backend/voice/     Mazed Percept-1 LiveKit worker (python -m voice.agent dev)
backend/tests/     engine, wrappers, agent, inference, self-undo, voice, world, demo path
web/               Vue 3 + Vite: History UI, task buttons, conflict dialog, World Grid, Mazed call panel
docs/              API contract, task cards, workstream briefs, pitch script
video/             Remotion project for the launch film (storyboard.json drives the cut)
scripts/           dev, tunnel, demo_reset (reset is an alias), google_auth, install_mazed
.cursor/skills/    the shared project skill every agent loaded
```

## Adding a service

Copy `services/demo.py`: tools on a `FastMCP` server, an `EFFECTS` entry per world-changing tool that
returns an `UndoPlan` (undo call, read call, expected state after undo, colour), `READS` for read-only
tools, and `configured()` checking its env vars. Add the module name to `SERVICES` in `server.py`.

## What's next

- **Technical:** package Strg+Z as an installable MCP gateway (`uvx strgz`) with drop-in adapters for
  Linear, Notion, Jira and HubSpot, plus signed audit logs.
- **Users:** teams that let agents act in customer-facing tools (support refunds, sales outreach, ops).
  Undo is what makes giving an agent a real inbox acceptable.
