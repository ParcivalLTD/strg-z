# Strg+Z für die Welt: build plan for Fri 18 Dec

A proxy that gives any agent undo for real-world actions. The moment that wins: the judge drags a slider
back and watches invites, Slack posts, commits and payments disappear from real apps.

Pitch: "Nobody gives an agent their real inbox, because it can't take anything back. Mine can."

## What changed since the November plan

| Topic | November plan | Today |
|---|---|---|
| Prizes | Unannounced | 1st "build something cool" EUR 1,500 · 2nd "see and talk" (Mazed) EUR 1,000 + 500 credits · 3rd shared workspace (Imploa) · 4th crypto |
| Voice | Grok Voice asks before red actions | **Mazed Percept-1** sees and talks. Same product, and it enters Strg+Z for the Mazed prize too |
| Voice plumbing | One websocket | Percept-1 runs only as a participant in a **LiveKit room** (Python plugin `livekit-plugins-mazed` 0.1.0, private beta, not on PyPI). Needs a LiveKit Cloud project + a small voice-agent process + a call panel in the UI |
| Credits | Grok, Cursor, Grok Bot, Mazed | Grok Build (Cursor) $30, Mazed $50, Apify $50, Olostep 50k. Apify/Olostep are not needed: ignore them |
| Judges, criteria | Unknown | Still unknown: ask at the desk before 13:00 |
| Build help | Cursor cloud agents for wrappers | Claude Code builds the core and wrappers in parallel; Cursor stays available for the same |

## The Mazed piece: see and talk (target: Mazed prize)

Three moments, in priority order:

1. **Voice rewind.** "Undo everything since I sat down." Percept-1 calls `rewind`, narrates each undo and says
   aloud which one it couldn't undo.
2. **Ask aloud before red.** An email past its hold, or an unknown tool with no undo: it asks; "no" blocks it.
3. **Reads the task card.** The judge holds a printed task card up to the camera; Percept-1 reads it and the
   agent runs it. Nobody types on your laptop.

Tools exposed to Percept-1 (all call the local backend): `run_task(text)`, `list_recent(n)`,
`rewind(scope)` with scope = "all" | "last" | "N minutes", `confirm(action_id, approve)`.

## Timeline (today)

Each block has a test that says it is done; don't move on until it passes.

| Time | Build | Done when |
|---|---|---|
| 12:15–12:50 | Repo, core engine (journal, rewind, verify, conflict check), UI shell with slider, demo service | Demo actions appear live; slider back makes them undone; Ctrl+Z works |
| 12:50–13:40 | Calendar, Slack, GitHub, Stripe wrappers (built in parallel), each tested against your real accounts | Each: do → undo → re-read shows the original state |
| 13:40–14:20 | Grok tool-calling loop (fallback agent) + 6 task cards; `/mcp` through the tunnel | All 6 cards run through the loop and land on the timeline |
| 14:20–14:50 | Gmail with hold (draft) + correction email; colours | Held email turns green on rewind, a sent one red with its correction |
| 14:50–15:20 | Grok Bot custom connector via tunnel, with an "Ask first" rule for red tools | Grok Bot runs the cards through the proxy |
| 15:20–16:15 | Mazed: LiveKit room, voice agent with the four tools, call panel in the UI | Voice rewind and the aloud confirmation work |
| 16:15–16:30 | Unknown-tool inference, only if everything above is green | Third-party tool undone, re-read shows no diff |
| **16:30** | **Feature freeze** | |
| 16:30–17:30 | Rehearse the table demo 5×, fix only demo-path bugs, finish `scripts/reset.sh` | Five clean runs in a row |
| 17:30–17:45 | Record the backup video | File on the desktop |
| 17:45–18:00 | Reset the world, close every other window | Screens empty, slider at zero |
| 18:00–19:30 | Table demos; reset between judges | |
| 19:30–20:00 | Projector test, big fonts (`?stage=1`), stage script once | |

## Cut order if late (decide now, not at 16:00)

1. Unknown-tool inference
2. Task card via camera (keep voice rewind + aloud confirm)
3. Grok Bot connector (the fallback loop runs the same cards: "the proxy is the product")
4. Gmail

Never cut: the slider + Calendar, Slack, Stripe with verified undo and the conflict check.

## Undo table (what each wrapper must implement)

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

Rules: **hold, don't send** (red things wait visibly) · **authorise, don't charge** · **every undo is
re-read; unverified shows red, never green** · **conflict check**: if the object no longer matches what the
agent left, stop and ask (overwrite / keep) instead of overwriting a person.

## Setup still needed from you

- [ ] Fill `.env` with your prepared tokens (Google files go in `secrets/`)
- [ ] Tunnel: `sudo pacman -S cloudflared` (or ngrok if you reserved a static domain)
- [ ] LiveKit Cloud: create a free project at cloud.livekit.io → `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`
- [ ] Redeem credits: Cursor ($30), Mazed key is already in `.env`
- [ ] Print or write the 6 task cards

## Questions to ask on site

- Hosts: judging criteria and judges? Table demos or stage only? Does the repo need to be public?
- SpaceXAI staff: how does Grok Bot treat custom connectors (timeouts, auth headers, tool-list refresh)?
- Mazed staff: concurrent sessions per key, best LiveKit region, latency in a loud room, voice `sophie` vs `derek`.

## Demo scripts and answers

Unchanged from the November plan: table demo (2 min), stage demo (3 min), "isn't this Rubrik?",
"what if undo makes it worse?", "tools without a delete?", "does it scale?". Add for Mazed:
"It can see the task card and it asks out loud before anything it can't take back."
