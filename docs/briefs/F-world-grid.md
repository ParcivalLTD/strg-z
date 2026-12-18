# Brief F — Live Second-Screen "World Grid" (`/world`) for Zero-Signup Apps

**Branch:** `feat/world-grid`
**Owner:** Grok Build Agent F (optional/parallel — huge visual win for second screen!)

> **Wave 2 (runs in parallel with G and H):** you own `backend/strgz/server.py`, `backend/strgz/services/demo.py`,
> `web/src/components/WorldGrid.vue` and the world-mode part of `web/src/App.vue`. Agent G adds two lines to
> App.vue (a connection banner) and owns `style.css` stage rules, `Scrubber.vue` and `scripts/demo_reset.sh`;
> agent H owns `README.md`. Stay out of those so the three PRs merge cleanly. Follow the `strgz-hackathon`
> skill in `.cursor/skills/`. PR title starts with `Workstream F:`.

## Why This Matters
Judges want to SEE real app windows fill up and empty when they drag the slider. GitHub (`github.com/ParcivalLTD/strgz-demo-sandbox`) and Mailpit (`http://localhost:8025`) already have live real browser tabs. For any service running on the built-in `demo` world (Calendar, `#team` Chat, Payments, Drafts) — so you don't need 4 SaaS logins — this gives you a crisp, realistic **4-pane second-screen browser tab (`http://localhost:5173/?world=1`)** that updates instantaneously over SSE as actions happen and rewind!

## Goals
1. **Backend snapshot endpoint (`backend/strgz/server.py`):**
   - `GET /api/demo/world` → returns live state of `demo.WORLD` (`events`, `messages`, `payments`, `drafts`, `sent`) plus Mailpit inbox summary if `MAILPIT_API_URL` is configured.
   - `POST /api/demo/edit-event/{event_id}` (`{"title": "..."}`) → calls `demo.person_edits_event(event_id, title)` and broadcasts a `world` SSE event so a judge can literally click **Edit** right inside the Calendar card on the second screen and trigger `UNDO_CONFLICT` when they rewind!
   - Publish `w.bus.publish("world", snapshot)` whenever `demo` mutates or resets.
2. **Frontend Second-Screen Grid (`web/src/components/WorldGrid.vue`, rendered when `?world=1`):**
   - Clean 2×2 full-viewport grid mimicking 4 crisp real apps:
     1. **Calendar** (shows events with times & guest badges + inline **"Edit title (as human)"** button for live `UNDO_CONFLICT`!)
     2. **#team Chat** (Slack-style channel message feed — messages visibly pop in and vanish on rewind!)
     3. **Payments Ledger** (Stripe-style table with `requires_capture` amber/blue pill flipping cleanly to `canceled` green pill on rewind!)
     4. **Mail (Drafts & Sent)** (shows held Drafts with live countdown bar disappearing before send, or Sent + Correction email once released!)
   - Subscribes to `/api/events` SSE (`action`, `world`, `reset`) so every change animates smoothly with zero manual refresh.

## Verification Gate (Must Pass Before Finishing)
1. `GET /api/demo/world` returns updated state after `POST /api/demo/act` and clears after `POST /api/reset` (test in `backend/tests/test_world.py`).
2. `cd web && pnpm build` succeeds with zero TypeScript errors.
3. Open `http://localhost:5173/?dev=1` in Window 1 and `http://localhost:5173/?world=1` in Window 2 — acting and dragging the slider visibly populates and empties Window 2 live!
