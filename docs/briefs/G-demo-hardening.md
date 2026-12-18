# Brief G — Demo Hardening: One-Command Reset, Demo-Path Test, Failure States

**Owner:** Grok Build Cloud Agent G (wave 2, parallel with F and H)
**Skill:** follow `.cursor/skills/strgz-hackathon` (SKILL.md, then `references/backend.md` and `references/frontend.md`).

## Why This Matters
From 18:00 the same laptop demos to judge after judge. Between judges the real apps must be empty again in
one command, the demo path must be proven by a test rather than by hope, and nothing may ever show a blank
screen or a stack trace on the projector. Demo & pitch is 15% of the score, and one broken reset costs
every judge after it.

## Files You Own (F and H run at the same time)
- New: `scripts/demo_reset.sh`, `backend/tests/test_demo_path.py`, `web/src/components/ConnectionBanner.vue`.
- Edit: `web/src/style.css` (stage rules only), `web/src/components/Scrubber.vue`, `web/src/api.ts` (only
  what the banner needs).
- `web/src/App.vue`: **only** import the banner and render it once. Agent F also edits App.vue (world mode);
  keep your change to those two lines so the merge stays trivial.
- Do **not** touch `backend/strgz/server.py`, `services/demo.py` or `README.md` (F and H own them).

## Goals
1. **`scripts/demo_reset.sh`: back to a clean slate in one command.**
   - `POST /api/rewind {"to_id": 0}` first, so the real apps (Calendar, Slack, Stripe, Gmail drafts, GitHub
     sandbox, board) are emptied by the undo engine itself. Only then `POST /api/reset` to clear the journal.
     `scripts/reset.sh` only does the second half; leave it in place.
   - If the rewind stops on a conflict (a row in `conflict`), resolve it as "overwrite" via
     `POST /api/conflict/{id}` (read `docs/api.md` for the body) and rewind again. At most 3 rounds.
   - Clear the Mailpit inbox if `MAILPIT_API_URL` is set (`DELETE /api/v1/messages`).
   - Finish by printing one line per status still on the timeline and exit non-zero if any row is still in
     effect (`done`, `held`, `pending`) or `failed`, so the operator knows before the next judge sits down.
   - Works with only `curl` and `jq`; the base URL comes from `STRGZ_URL` (default `http://localhost:8000`).
2. **`backend/tests/test_demo_path.py`: the judge's path as a test, no network.**
   - With the in-memory demo world (`STRGZ_DEMO=1`, see `services/demo.py`) and without Grok: drive the
     tool calls the six task cards in `docs/task-cards.md` would make, through the proxy (the same way
     `tests/test_engine.py` calls tools), so every call is journaled.
   - Then: the "person edits the event by hand" step (`demo.person_edits_event`), a rewind to 0, and assert:
     the edited event stops as `conflict`; after resolving it, the demo world is empty; every other row is
     `undone` or `compensated`; nothing is `failed`.
   - Also assert that a released (sent) email ends as `compensated` with a correction, never `undone`.
3. **No blank or broken screen, ever.**
   - `ConnectionBanner.vue`: when `/api/events` (SSE) drops or `/api/health` fails, show a calm one-line
     banner ("Reconnecting to the proxy…") and retry with backoff; hide it when the stream is back. No
     console spam, no alert boxes.
   - Empty timeline: a short intentional empty state ("No agent actions yet. Pick a task card.").
   - Slider: arrow keys move one stop, Home goes to 0, and focus is visible (a judge may use the keyboard).
   - `?stage=1`: check readability at 1920×1080 from three metres: body text ≥ 20 px, contrast ≥ 4.5:1, the
     red/amber/green status colours distinguishable, nothing scrolls sideways at 1280×720.

## Verification Gate (must pass before opening the PR)
1. `cd backend && uv run pytest -q` is green, including `tests/test_demo_path.py`.
2. `cd backend && uv run ruff check .` is clean (no new `noqa`, no disabled rules).
3. `cd web && pnpm build` succeeds with zero TypeScript errors.
4. `bash -n scripts/demo_reset.sh` passes, and the PR description shows its output against a running
   backend with `STRGZ_DEMO=1` after acting a few times (`POST /api/demo/act`): all rows undone, exit 0.
5. PR title starts with `Workstream G:`; the description lists each goal with how it was verified.
