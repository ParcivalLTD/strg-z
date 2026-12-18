# Strg+Z für die Welt

Undo for AI agents acting in real apps.

**2-min video:** _fill in_ · [Architecture](#architecture)

## The problem

Nobody gives an agent their real inbox, calendar or payment keys, because a wrong action cannot be taken
back. Existing "agent rewind" tools restore systems they already protect; they do not undo an invite,
a Slack post, a GitHub push or a Stripe authorisation in someone else's app. Strg+Z sits in front of any
agent as a proxy: every tool call is logged, held when it would be irreversible, and rewindable with a
re-read that proves the undo.

## What it does

- **Undo back to here, newest first** — a plain history list of what the agent changed; hover any row to undo it
  and everything newer, in reverse order, each one checked in the real app
  ([`web/src/components/History.vue`](web/src/components/History.vue)).
- **Verified undo** — after every undo the engine re-reads the object; unverified never becomes `undone`
  ([`backend/strgz/engine.py`](backend/strgz/engine.py)).
- **Conflict check** — if a person changed the object after the agent, rewind stops and asks keep vs
  overwrite ([`web/src/components/ConflictDialog.vue`](web/src/components/ConflictDialog.vue)).
- **Holds and ask-first** — email waits as a draft; Stripe authorises with manual capture; red actions
  need a human yes before they run.
- **The agent undoes its own mistakes** — undo is also a tool for the agent: `strgz_my_actions` lists
  what it did, `strgz_undo` takes back one of its own actions with the same conflict check and re-read.
  Tell it "wrong client: that was Apex, not Acme" (task card 7) and it finds its Acme actions, undoes
  them and redoes them for Apex. It can't touch a person's or another agent's actions
  ([`engine.py`](backend/strgz/engine.py) `undo_own`, [`test_self_undo.py`](backend/tests/test_self_undo.py)).
- **Undo for unknown tools** — when no hand-written undo exists, Grok proposes a read + reverse call and
  the re-read proves it ([`backend/strgz/infer.py`](backend/strgz/infer.py), project board in
  [`backend/strgz/thirdparty/board.py`](backend/strgz/thirdparty/board.py)).
- **Mazed voice and camera** — speak tasks and rewinds; the agent asks aloud before red actions
  ([`backend/voice/`](backend/voice/), [`web/src/components/VoiceCallPanel.vue`](web/src/components/VoiceCallPanel.vue)).

## Architecture

```mermaid
flowchart LR
    A[Agents: Grok loop · Mazed voice · any MCP client] -->|MCP| P[Strg+Z proxy /mcp]
    P -. strgz_my_actions · strgz_undo .-> A
    P --> E[Undo engine: plan · hold · ask first]
    E --> J[(Journal SQLite)]
    E --> S[Wrappers: Calendar · Gmail · Slack · GitHub · Stripe]
    E -. unknown tool .-> I[Grok infers read + reverse, re-read proves it]
    J -->|SSE| U[Timeline + slider UI]
    U -->|rewind| E
```

Proxy and API: [`backend/strgz/server.py`](backend/strgz/server.py). Engine:
[`backend/strgz/engine.py`](backend/strgz/engine.py). Wrappers:
[`backend/strgz/services/`](backend/strgz/services/). Inference:
[`backend/strgz/infer.py`](backend/strgz/infer.py). Voice worker: [`backend/voice/`](backend/voice/).
UI ↔ backend contract: [`docs/api.md`](docs/api.md).

## Real vs simulated

| Real (demo sandboxes) | Simulated |
|---|---|
| Google Calendar and Gmail on the demo Google accounts | In-memory demo world (`STRGZ_DEMO`, [`services/demo.py`](backend/strgz/services/demo.py)) |
| Slack in the demo workspace | Project board standing in for a third-party tool with no hand-written undo ([`thirdparty/board.py`](backend/strgz/thirdparty/board.py)) |
| GitHub on the sandbox repo `ParcivalLTD/strgz-demo-sandbox` (rewind force-moves branches) | In-browser mock UI (`?mock=1`) — no backend, no secrets |
| Stripe in **test mode** only (`sk_test_…`; live keys refused) | |

Mailpit (`:8025`) is a local real SMTP inbox used when Google OAuth is not configured.

## Scoring

| Criterion | Weight | Proof in this repo |
|---|---|---|
| Agent capability | 30% | Grok runs the seven [task cards](docs/task-cards.md) through `/mcp`, and in card 7 fixes its own wrong-client mistake by listing and undoing its own actions (`strgz_my_actions`, `strgz_undo`) ([`agent.py`](backend/strgz/agent.py), [PR #2](https://github.com/ParcivalLTD/strg-z/pull/2)); Mazed voice tools call the same API ([PR #3](https://github.com/ParcivalLTD/strg-z/pull/3)); unknown-tool undo via [`infer.py`](backend/strgz/infer.py) |
| Usefulness & impact | 25% | Real Calendar, Gmail/Mailpit, Slack, GitHub and Stripe test-mode wrappers under one rewind slider; holds keep mail and charges from going out until release |
| Use of Grok Build | 15% | Built end-to-end with **Grok Build & Cursor** parallel cloud/local agents across workstreams A–K, contract briefs in [`docs/briefs/`](docs/briefs/), shared skill [`.cursor/skills/strgz-hackathon`](.cursor/skills/strgz-hackathon), and PRs #1–#14 merged after verification gates — see [How it was built](#how-it-was-built) |
| Creativity | 15% | Holds + ask-first for "irreversible" actions; inferred undo for tools with no `EFFECTS` entry; conflict check that refuses to overwrite a person |
| Demo & pitch | 15% | Plain-language History UI ([PR #14](https://github.com/ParcivalLTD/strg-z/pull/14)), live second-screen World Grid (`?world=1`, [PR #8](https://github.com/ParcivalLTD/strg-z/pull/8), [PR #12](https://github.com/ParcivalLTD/strg-z/pull/12)), clickable task buttons ([PR #4](https://github.com/ParcivalLTD/strg-z/pull/4)), Mazed voice call panel ([PR #3](https://github.com/ParcivalLTD/strg-z/pull/3)), and one-command [`demo_reset.sh`](scripts/demo_reset.sh) ([PR #7](https://github.com/ParcivalLTD/strg-z/pull/7)) |

## Quickstart

```bash
cp .env.example .env        # then fill in the services you want live
scripts/dev.sh              # API :8000, UI :5173, MCP :8000/mcp
```

URL modes (UI at `http://localhost:5173/`):

| Query | Effect |
|---|---|
| `?dev=1` | Demo buttons and in-memory world tools |
| `?world=1` | Live second-screen 4-pane World Grid (Calendar with human-edit button, Chat, Payments, Mail) |
| `?stage=1` | Projector-friendly stage layout (`≥ 20 px`, high contrast) |
| `?mock=1` | Whole timeline/slider in the browser with a simulated world (no backend) |

```bash
cd backend && uv run pytest -q && uv run ruff check strgz tests
```

With `XAI_API_KEY` or `STRGZ_USE_GROK_CLI=1` (signed-in `grok` CLI), run the cards:

```bash
cd backend && uv run python -m strgz.agent --all     # or --card 4, or free text
```

Voice (Mazed): `scripts/install_mazed.sh`, set `MAZED_API_KEY` + `LIVEKIT_*`, start the API, then
`cd backend && uv run python -m voice.agent dev`. UI button **Talk to Strg+Z (Mazed)** joins room
`strgz-demo` via `POST /api/voice/token`.

## How it was built

Built at the Grok Build Hackathon Vienna, 18 Dec 2026, with **Cursor & Grok Build** parallel Cloud Agents (`PR #1`–`#14`):

![Grok Build parallel cloud agents](docs/assets/grok-build-agents.png)

### Workstreams

| Workstream | Brief | PR | What landed | Verified by (brief gate) |
|---|---|---|---|---|
| Core + contract | — | — (main session) | Undo engine, journal, FastAPI `/api` + `/mcp`, demo service, scripts, [`docs/api.md`](docs/api.md) | `pytest` + `ruff` on engine tests |
| Timeline UI | — | merge `ui-timeline` | Live action timeline, scrubber, conflict dialog | UI build; contract for conflict expected/actual |
| A Calendar / Gmail / Mailpit | [A](docs/briefs/A-calendar-gmail.md) | — (commit on main) | Google Calendar + Gmail draft hold + Mailpit fallback | [`test_calendar_gmail.py`](backend/tests/test_calendar_gmail.py); `pytest` + `ruff` |
| B Slack / GitHub | [B](docs/briefs/B-slack-github.md) | — (commit on main) | Slack post/edit undo; GitHub sandbox branch/file undo | [`test_slack_github.py`](backend/tests/test_slack_github.py); `pytest` + `ruff` |
| C Stripe | [C](docs/briefs/C-stripe.md) | [#1](https://github.com/ParcivalLTD/strg-z/pull/1) | Manual-capture PaymentIntent; cancel/refund verified by re-read | [`test_stripe.py`](backend/tests/test_stripe.py); live test-mode gate; `pytest` + `ruff` |
| D Agent + infer | [D](docs/briefs/D-agent-loop-and-infer.md) | [#2](https://github.com/ParcivalLTD/strg-z/pull/2) | Grok loop, six task cards, unknown-tool undo inference | [`test_agent.py`](backend/tests/test_agent.py), [`test_infer.py`](backend/tests/test_infer.py); `pytest` + `ruff` |
| E Mazed voice | [E](docs/briefs/E-mazed-voice.md) | [#3](https://github.com/ParcivalLTD/strg-z/pull/3) | Percept-1 LiveKit worker, token API, call panel | [`test_voice.py`](backend/tests/test_voice.py); `pnpm build`; `pytest` + `ruff` |
| F Judge UI (wave 1) | [F](docs/briefs/F-world-grid.md) | [#4](https://github.com/ParcivalLTD/strg-z/pull/4) | Clickable task cards bar + live Board panel | `pnpm build`; board API tests |
| I Live test fixes | [I](docs/briefs/I-live-test-fixes.md) | [#5](https://github.com/ParcivalLTD/strg-z/pull/5) | Grok CLI inference cwd fix, `grok-loop` agent header, journal steps | `pytest` + `ruff` + live Grok CLI board undo |
| H Judge README | [H](docs/briefs/H-readme-for-judges.md) | [#6](https://github.com/ParcivalLTD/strg-z/pull/6) | Architecture Mermaid diagram, rubric table, git-grounded build log | Secret audit + preflight |
| G Demo hardening | [G](docs/briefs/G-demo-hardening.md) | [#7](https://github.com/ParcivalLTD/strg-z/pull/7) | [`scripts/demo_reset.sh`](scripts/demo_reset.sh), [`test_demo_path.py`](backend/tests/test_demo_path.py), `ConnectionBanner`, stage readability | `pytest` + `pnpm build` + live reset check |
| F World Grid (wave 2) | [F](docs/briefs/F-world-grid.md) | [#8](https://github.com/ParcivalLTD/strg-z/pull/8) | Live 4-pane second-screen `?world=1` grid + human-edit conflict button | [`test_world.py`](backend/tests/test_world.py); `pnpm build` |
| J Frontend restyle | [J](docs/briefs/J-frontend-cursoraustria-restyle.md) | [#9](https://github.com/ParcivalLTD/strg-z/pull/9) | Brutalist-minimalist obsidian design tokens & visual polish | `pnpm build`; live `1920×1080` + `?stage=1` QA |
| K Trusted agent loop | [K](docs/briefs/K-agent-loop-tools-and-trust.md) | [#10](https://github.com/ParcivalLTD/strg-z/pull/10) | Trusted `.scratch/grok-agent/` runner using proxy tools only | Live backend run across all task cards |
| Tape UI + World Board | — | [#11](https://github.com/ParcivalLTD/strg-z/pull/11), [#12](https://github.com/ParcivalLTD/strg-z/pull/12) | Tape playhead UI (since replaced) + unknown Board tile in `?world=1` | `pnpm build`; live stack verified |
| Design Guidelines + History UI | — | [#13](https://github.com/ParcivalLTD/strg-z/pull/13), [#14](https://github.com/ParcivalLTD/strg-z/pull/14) | Researched [`design.md`](.cursor/skills/strgz-hackathon/references/design.md) + light plain-language history list (`History.vue`, `TaskButtons.vue`, `describe.ts`) | `pnpm build`; mock, live, stage and phone checked |

Merge commits: `git log --merges` shows PRs #1–#14 plus `ui-timeline`.

### How the work was split

1. **Contract first** — [`docs/api.md`](docs/api.md) and the core engine on main, so every wrapper and the UI
   shared one shape for actions, colours, holds, conflicts and SSE.
2. **Parallel briefs** — [`docs/briefs/`](docs/briefs/) A–F, each with owned files so agents did not collide.
3. **Shared project skill** — every agent loaded [`.cursor/skills/strgz-hackathon`](.cursor/skills/strgz-hackathon)
   (demo rules, never mock core undo, secrets stay out of git).
4. **PRs after tests** — C–F merged as PRs #1–#4 once their brief gates passed; A/B landed as agent commits
   on main with the same pytest/ruff gate.

### Humans vs agents

| Who | What (from the log) |
|---|---|
| Human (Julian) | Architecture, API contract, brief specs (`docs/briefs/`), `.cursor/skills/strgz-hackathon`, live service wiring, merge integration, demo rehearsal |
| Grok Build & Cursor agents | Core engine + timeline/history UI, wrappers A–C, agent loop + infer (D/I/K), Mazed voice (E), task cards + World Grid (F), demo hardening (G), judge README (H), UI iterations (J, Tape, History) |

Where the log does not say who did a line of work, it is left out.

### One hard problem

No standalone `XAI_API_KEY` on the laptop. Agent D's loop and unknown-tool inference had to run on the
signed-in Grok Build CLI instead. A follow-up commit
([`2fa1c3a`](https://github.com/ParcivalLTD/strg-z/commit/2fa1c3a)) wired `STRGZ_USE_GROK_CLI` so
`agent.py` / `infer.py` call `grok -p …` headlessly when the API key is empty, and fixed Stripe
`automatic_payment_methods` so test-mode charges confirm without redirects.

## Run

```bash
cp .env.example .env        # then fill it in
cd backend && uv sync && cd ..
cd web && pnpm install && cd ..
scripts/dev.sh              # API :8000, UI :5173, MCP :8000/mcp
```

Without credentials the in-memory demo service works: open `http://localhost:5173/?dev=1`. Point any MCP
client at `http://localhost:8000/mcp`.

## Layout

```
backend/strgz/
  engine.py        undo middleware, rewind, verify, conflict check, holds, ask-first
  effects.py       the contract a service wrapper implements (EffectSpec, UndoPlan, Call)
  journal.py       SQLite action log + event bus
  server.py        FastAPI: /api/* for the UI, /mcp for agents
  agent.py         Grok agent loop: MCP client that runs the task cards (CLI + /api/agent/run)
  infer.py         undo for unknown tools: Grok picks a read + reverse call; re-read proves it
  services/        Calendar, Gmail, Mailpit, Slack, GitHub, Stripe, demo
  thirdparty/      in-memory project board with no hand-written undo (exercises infer.py)
backend/voice/     Mazed Percept-1 LiveKit worker (`python -m voice.agent dev`)
docs/task-cards.md the seven cards the judge picks from
docs/briefs/       one brief per Grok Build workstream
web/               Vue 3 + Vite timeline, slider, task cards, Board panel, Mazed call panel
scripts/           dev, tunnel, demo_reset (reset is an alias), google_auth, install_mazed
```

## Adding a service

Copy `services/demo.py`: tools on a `FastMCP` server, an `EFFECTS` entry per world-changing tool that
returns an `UndoPlan` (undo call, read call, expected state after undo, colour), `READS` for read-only tools,
and `configured()` checking its env vars. Add the module name to `SERVICES` in `server.py`.

## Tests

```bash
cd backend && uv run pytest -q && uv run ruff check strgz tests
```

The model is scripted in the default tests. `tests/test_live_grok.py` runs every card against real Grok
and rewinds everything; it is skipped without `XAI_API_KEY`.

## What's next

- **Technical:** package Strg+Z as an installable MCP gateway (`uvx strgz`) with drop-in adapters for Linear, Notion, Jira, and HubSpot, plus signed webhook audit logs.
- **Users:** teams that let agents act in customer-facing tools (support refunds, sales outreach, ops) —
  undo is what makes giving an agent a real inbox acceptable.
