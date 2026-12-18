# Strg+Z für die Welt: build plan for Fri 18 Dec

A proxy that gives any agent undo for real-world actions. The moment that wins: the judge drags a slider
back and watches invites, Slack posts, commits and payments disappear from real apps.

Pitch: "Nobody gives an agent their real inbox, because it can't take anything back. Mine can."

## Rules of the day (from the organisers, 18 Dec)

**Submission** at https://cursoraustria.com/submit, **open until 18:00** (aim for 17:45).
- One project per team. Sign in with GitHub, pick the team's **public** repo, answer short questions about
  the project and **how you built it with Grok Build**.
- Provide **either a pitch video (max 2 min) or a live working demo**. Do both: the backup video doubles as
  the submission video.

**Judging**: one round per challenge, then the finalists pitch live. Each criterion is scored 1–10:

| Criterion | Weight | How Strg+Z scores it |
|---|---|---|
| Agent capability | 30% | Grok agent runs multi-step task cards across real apps; infers undo for tools it has never seen; voice agent rewinds and asks before red actions |
| Usefulness & impact | 25% | Undo is what lets you give an agent your real accounts |
| Use of Grok Build | 15% | Everything after the base is built by parallel Grok Build agents, one per workstream, with clean commits; documented in the README |
| Creativity | 15% | Holds turn "irreversible" actions reversible; undo for tools nobody wrote an undo for; the conflict check |
| Demo & pitch | 15% | The judge does the damage and drags the slider; real apps on a second screen |

**Schedule**: build ends 18:00 · judging and food 18:00 · winners and demos 20:00 · event ends 21:30.

**Challenges**: everyone competes for 1st (EUR 1,500). "Pick a challenge on top": Mazed (EUR 1,000 + 500
credits), Beyond the Terminal (EUR 1,000), Onchain agents (EUR 500).

**Judges**: 16 founders, engineers and researchers (list on cursoraustria.com). Among them a cybersecurity
founder and AI-agent builders: the conflict check, ask-first and honest red resonate with them.

## Decisions

1. **Build Strg+Z.** Don't switch ideas.
2. **One challenge on top: Mazed.** The site reads as one challenge per team; confirm with a host. Crypto
   escrow is dropped.
3. **Everything from here on is built in Grok Build.** The base (plan, core engine, tests, scripts) was built
   with Grok Build before 12:40. Grok Build's parallel agents build the wrappers, the agent loop, the voice
   agent and the unknown-tool inference; Grok Build writes the briefs, reviews, tests and merges. The README
   says honestly which parts came from where.
4. **The core is done; don't rebuild it.** `backend/strgz/engine.py` already has the middleware, journal,
   rewind with re-read verification, conflict check, holds and ask-first, with 10 passing tests.
5. **Colours are fixed per service**, never decided by a model. Grok is only used for tools it has never seen.

## Priority (cut from the bottom)

1. **Never cut:** slider + real Calendar, Slack, Stripe with verified undo + conflict check
2. Grok agent loop running the task cards, one of them multi-step (agent capability, 30%)
3. Mazed voice: voice rewind + ask aloud before red; task card via camera last (the challenge)
4. Unknown-tool undo inference (capability + creativity)
5. GitHub wrapper, then Gmail with hold
6. **Cut first:** Grok Bot custom connector (not in the rubric; the own loop on the same proxy suffices)

## Timeline

Each block has a test that says it is done; don't move on until it passes.

| Time | Who | Build | Done when |
|---|---|---|---|
| ~12:40 | Grok Build | Repo, core engine, demo service, scripts, plan | ✅ done: 10 tests, MCP over HTTP verified |
| 12:40–13:00 | You | Open repo in Grok Build; fill `.env`; LiveKit project; ask host about one-vs-several challenges | `.env` filled, `scripts/tunnel.sh` prints a URL |
| 12:40–13:00 | Grok Build | Merge the timeline UI (built in parallel); write 4 Grok Build briefs in `docs/briefs/` | UI shows demo actions live; briefs exist |
| 13:00–14:00 | Grok Build ×4 | A: Calendar · B: Slack + GitHub · C: Stripe · D: Grok agent loop + 6 task cards | Each wrapper: do → undo → re-read original state; loop runs all cards |
| 14:00–14:30 | You + Grok Build | Integration: real apps behind the slider, second-screen grid | Judge flow works end to end on real apps |
| 14:30–15:30 | Grok Build | Mazed: LiveKit room, voice agent with tools, call panel in the UI | Voice rewind + aloud confirmation work |
| 15:30–16:15 | Grok Build | Unknown-tool inference, then Gmail hold if time | Third-party tool undone, re-read shows no diff |
| **16:15** | You | **Cut decision** by the priority list | |
| **16:30** | | **Feature freeze** | |
| 16:30–17:15 | You | Rehearse the table demo 5×; finish `scripts/reset.sh` | Five clean runs in a row |
| 17:15–17:30 | You | Record ≤2-min video (backup + submission) | File on the desktop |
| 17:30–17:45 | You + Grok Build | README "How it was built"; secrets check; repo public; **submit** | Submission confirmed |
| 18:00–20:00 | You | Judging round; reset between judges | |
| 20:00 | You | Finalists pitch live: projector test, `?stage=1` | |

## Grok Build workstreams (for the 15%)

Run them in parallel in Grok Build's agents window, one branch each, and take a screenshot of the window
for the submission. Each gets a brief in `docs/briefs/` that names its files, the contract
(`backend/strgz/effects.py`, template `backend/strgz/services/demo.py`) and the test that must pass.

| Agent | Files | Done when |
|---|---|---|
| A Calendar | `services/calendar.py`, tests | create (with/without guests), rename → undo → re-read |
| B Slack + GitHub | `services/slack.py`, `services/github.py`, tests | post/edit, push/branch/issue → undo → re-read |
| C Stripe | `services/stripe_.py`, tests | manual-capture charge → cancel → re-read `canceled` |
| D Agent loop | `strgz/agent.py`, `docs/task-cards.md` | Grok calls tools via `/mcp`, all 6 cards land on the timeline |
| E Mazed (later) | `voice/agent.py`, `web` call panel | voice rewind + ask aloud |
| F Unknown tool (later) | `strgz/infer.py` | inferred undo verified by re-read |

## Pitch (2 min, in rubric order)

1. 0:00 Problem in one line (usefulness).
2. 0:10 The judge picks task cards; the agent runs them across real apps (capability). One card is multi-step.
3. 0:50 The judge edits the calendar event by hand.
4. 1:00 The judge drags the slider back: everything disappears newest first; the edited event stops with
   "someone changed this after me: keep or overwrite?"; the sent email shows honest red with its correction.
5. 1:30 An unknown tool gets undone, proven by re-reading (creativity).
6. 1:45 "Built with parallel Grok Build agents. It's a proxy, so any agent gets undo."

Mazed round: start with voice. "Undo everything since I sat down", and the red-action confirmation said aloud.

## Answers to have ready

- "Isn't this Rubrik Agent Rewind?" Rubrik rewinds data it already protects, for enterprises. This undoes
  actions in other people's apps, and works for tools nobody wrote an undo for. One proxy in front of any agent.
- "What if the undo makes it worse?" The conflict check stops and asks; every undo is re-read; unverified shows red.
- "Tools without a delete?" Red: held, or a human says yes first, and the screen says so.
- "Does it scale?" One undo step per tool, written once or inferred by Grok and verified.

## Undo table (what each wrapper implements)

| Service | Action | Undo | Colour |
|---|---|---|---|
| Calendar | create event, no guests | `events.delete` sendUpdates=none | green |
| Calendar | create event with guests | `events.delete` sendUpdates=all | amber: guests saw invite + cancellation |
| Calendar | change event | patch old fields back from snapshot (conflict check first) | green |
| Gmail | send, inside hold | proxy holds it as a draft; undo = `drafts.delete` | green |
| Gmail | send, after hold | trash own copy + send short correction | red |
| Slack | post as bot | `chat.delete` | green |
| Slack | edit message | `chat.update` back to old text | green |
| GitHub | push commit to branch | PATCH ref to old SHA, `force: true` (demo repo only) | green |
| GitHub | create branch | DELETE ref | green |
| GitHub | open issue | GraphQL `deleteIssue` (admin token) else close | green / amber |
| Stripe | charge, `capture_method=manual` | cancel PaymentIntent | green |
| Stripe | captured charge | refund | amber |
| Unknown MCP tool | anything | Grok picks read + reverse tool, verified by re-read | green only if diff empty, else red |

Rules: **hold, don't send** · **authorise, don't charge** · **every undo is re-read; unverified shows red,
never green** · **conflict check**: if the object no longer matches what the agent left, stop and ask.

## Mazed: how Percept-1 plugs in

Percept-1 runs only as a participant in a **LiveKit room**: Python plugin `livekit-plugins-mazed` 0.1.0
(private beta, wheel from percept.mazed.ai, needs `livekit-agents~=1.8`). Tools are LiveKit
`@function_tool` functions in our process; the browser joins the room with a LiveKit token from our backend.
`LIVEKIT_URL` must be public (LiveKit Cloud). Tools: `run_task(text)`, `list_recent(n)`, `rewind(scope)`,
`confirm(action_id, approve)`, all calling the local backend.

## Setup checklist

- [x] Repo, private on GitHub (make public before submitting)
- [x] `cloudflared` installed: `scripts/tunnel.sh`
- [ ] Fill `.env` with your tokens (Google files go in `secrets/`); set `STRGZ_CONNECTOR_TOKEN` before tunnelling
- [ ] LiveKit Cloud project → `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`
- [ ] Redeem Cursor credit ($30); Mazed key is already in `.env`
- [ ] Ask a host: one challenge on top, or several?
- [ ] Write or print the 6 task cards

## Considered and dropped

- Crypto escrow on Avalanche Fuji: new toolchain and a funded wallet, for a track you likely can't also enter.
- Grok as the green/amber/red classifier: fixed colours per service are more reliable.
- Apify and Olostep credits: not needed.
- Beyond the Terminal: not a fit.
