# Brief A — Google Calendar, Gmail (60s Hold) & Mailpit Fallback

**Branch:** `feat/calendar-gmail`
**Owner:** Grok Build Agent A (parallel with B, C, D)

## Goal
Implement real service wrappers following the exact contract in `backend/strgz/effects.py` and template `backend/strgz/services/demo.py`:
1. `backend/strgz/services/calendar.py` — Google Calendar API v3 (`google-api-python-client`)
2. `backend/strgz/services/gmail.py` — Gmail API v1 with 60–120s Draft hold (`hold=True`, `release=Call("send_draft", ...)`, `on_release` turning red with `send_correction`)
3. `backend/strgz/services/mailpit.py` — Local real SMTP + Mailpit REST (`127.0.0.1:1025` / `127.0.0.1:8025`) email wrapper with the exact same Draft-hold → Sent-red lifecycle so real emails land live in `http://localhost:8025` even if Google OAuth isn't configured yet.

## Strict Contract (`backend/strgz/effects.py`)
- Expose `mcp = FastMCP("<name>")`, `EFFECTS: dict[str, EffectSpec]`, `READS: set[str]`, `configured() -> bool`.
- Tool names inside each wrapper are local (no namespace prefix); `server.py` mounts with namespace.
- Read tools MUST return **normalised stable dicts** (no volatile etags/updated timestamps) and `ABSENT` (`{"exists": False}`) when deleted/missing. Undo verification & `UNDO_CONFLICT` compare these dicts for exact equality.
- Undo-side tools (`delete_event`, `delete_draft`, `send_draft`, `send_correction`) must NOT be in `EFFECTS` or `READS`.
- Do NOT edit `engine.py`, `journal.py`, or `effects.py`. Only add `"mailpit"` to `SERVICES` in `server.py` (or let the integrator wire it — note it in your PR summary).

## Required Tools & Undo Plans

### 1. `services/calendar.py` (`configured()` checks `settings.path(settings.google_token).exists()`)
- `create_event(title: str, start_iso: str, end_iso: str, guests: list[str] | None = None) -> dict`
  - No guests → **green**, undo = `delete_event(event_id, send_updates="none")`, expect = `ABSENT`.
  - With guests → **amber** (`note="Guests already got the invite; they will get a cancellation"`), undo = `delete_event(event_id, send_updates="all")`, expect = `ABSENT`.
- `update_event(event_id: str, title: str | None = None, start_iso: str | None = None, end_iso: str | None = None) -> dict`
  - `read_before` snapshots `get_event(event_id)` → **green**, undo patches old `title`/`start_iso`/`end_iso` back, `expect=None` (uses `before`).
- `delete_event(event_id: str, send_updates: str = "none") -> dict` (undo-side only)
- `get_event(event_id: str) -> dict` (in `READS`) → `{"exists": True, "title": ..., "start": ..., "end": ...}` or `ABSENT` (treat Google `status == "cancelled"` or HTTP 404/410 as `ABSENT`!).

### 2. `services/gmail.py` (`configured()` checks `settings.path(settings.google_token).exists()`)
- `send_email(to: str, subject: str, body: str) -> dict`: creates a real Gmail Draft (`drafts.create`), returns `{"draft_id": ..., "to": to, "subject": subject}`.
  - Initial `UndoPlan`: **green**, `hold=True`, `undo=Call("delete_draft", {"draft_id": ...})`, `read=Call("get_draft", {"draft_id": ...})`, `expect=ABSENT`, `release=Call("send_draft", {"draft_id": ...})`, `note="Held in Gmail Drafts until hold ends"`.
  - `on_release`: **red**, `compensating=True`, `undo=Call("send_correction", {"to": ..., "subject": ..., "message_id": ...})`, `note="Sent. Recipient keeps original; undo trashes your copy and sends a short correction"`.
- `send_email_now(to: str, subject: str, body: str) -> dict`: `EffectSpec(..., confirm=True)` — red irreversible action with ask-first confirmation (for demo finale).
- Undo/helper tools: `delete_draft`, `send_draft`, `send_correction` (trashes sent message + sends brief correction).
- `get_draft(draft_id: str) -> dict` (in `READS`): `{"exists": True, "subject": ...}` or `ABSENT`.

### 3. `services/mailpit.py` (`configured()` checks `MAILPIT_API_URL` set AND Gmail NOT configured so both don't duplicate email tools)
- Same `send_email` (holds draft locally until hold expires, on release delivers real SMTP email to `MAILPIT_SMTP_HOST:MAILPIT_SMTP_PORT` visible at `http://localhost:8025`), `send_email_now` (`confirm=True`), `delete_draft`, `send_draft`, `send_correction` (sends real `"Correction: ..."` SMTP email into Mailpit), `get_draft` (in `READS`).

## Verification Gate (Must Pass Before Finishing)
Write `backend/tests/test_calendar_gmail.py` using mocked Google API client + real/mocked Mailpit testing:
1. Calendar create (no guests → green, with guests → amber) → rewind → `get_event == ABSENT` → status `undone`.
2. Calendar human edit outside agent → rewind triggers `conflict` → `resolve_conflict("keep")` vs `resolve_conflict("overwrite")`.
3. Gmail & Mailpit held email: rewind inside hold → `undone` (green); release hold → turns `red` → rewind sends correction → status `compensated`.
4. Run `cd backend && uv run pytest -q && uv run ruff check strgz tests` — 100% pass.
