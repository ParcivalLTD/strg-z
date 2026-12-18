# Brief E — Mazed Percept-1 Voice Agent & Call Panel (Mazed Challenge: €1,000 + €500 Credits)

**Branch:** `feat/mazed-voice`
**Owner:** Grok Build Agent E (run once core wrappers land, ~14:30)

## Context (Already Provisioned)
- `MAZED_API_KEY` is ALREADY set in `.env`.
- A local LiveKit dev server (`strgz-livekit` Docker container) is ALREADY running on `ws://localhost:7880` with `LIVEKIT_API_KEY=devkey` and `LIVEKIT_API_SECRET=secret` in `.env` (can be swapped to LiveKit Cloud URL/keys in `.env` with zero code changes if Mazed Percept-1 requires public LiveKit).
- Per `PLAN.md`, Mazed Percept-1 runs as a participant in a LiveKit room via `livekit-plugins-mazed` (private beta wheel from `percept.mazed.ai`, needs `livekit-agents~=1.8`).
- `livekit-api` is already installed in `backend/pyproject.toml`.

## Goals
1. **`backend/voice/agent.py`** — LiveKit voice agent worker powered by Mazed Percept-1:
   - Joins LiveKit room `strgz-demo`.
   - Registers 4 `@function_tool` tools calling our local FastAPI backend (`http://127.0.0.1:8000`):
     - `run_task(instruction: str)` → triggers `POST /api/agent/run` with `{"text": instruction, "wait": True}` (so the judge can speak tasks aloud!)
     - `list_recent(limit: int = 6)` → calls `GET /api/actions` and summarizes recent actions with IDs, titles, colours, statuses.
     - `rewind(to_id: int = 0)` → calls `POST /api/rewind` with `{"to_id": to_id}` (`to_id=0` = *"Undo everything since I sat down!"*) and speaks back what was undone and whether any `conflict` or `red` item appeared.
     - `confirm_action(action_id: int, approve: bool)` → calls `POST /api/confirm/{action_id}` with `{"approve": approve}` (for red ask-first actions!) and `resolve_conflict(action_id: int, choice: str)` → `POST /api/conflict/{action_id}` with `{"choice": choice}` (`"keep"` or `"overwrite"`).
   - Subscribes to `GET /api/events` (SSE) in the background so whenever a **`pending` red action** or **`conflict`** appears on the journal, the voice agent **proactively speaks aloud** to the user: *"Hold on — sending that unheld email cannot be taken back. Should I allow it or block it?"*
2. **Backend Token Endpoint in `backend/strgz/server.py`:**
   - `POST /api/voice/token` → generates a signed LiveKit JWT (`livekit.api.AccessToken`) for room `strgz-demo` using `LIVEKIT_API_KEY` / `LIVEKIT_API_SECRET` and returns `{"url": settings.livekit_url, "token": jwt, "room": "strgz-demo"}`.
3. **Browser Call Panel in `web/`:**
   - Install `livekit-client` in `web/`.
   - Add a sleek compact **"Talk to Strg+Z (Mazed)"** button/panel in `AppHeader.vue` (connects browser mic + audio to the LiveKit room, shows live speaking indicator + last spoken command, mute/disconnect toggle).
4. **`scripts/install_mazed.sh`:**
   - Documented 5-line installer script for `uv sync --extra voice` + installing the `livekit-plugins-mazed` wheel (accepting wheel path/URL as `$1`).

## Verification Gate (Must Pass Before Finishing)
1. `POST /api/voice/token` returns a valid JWT decodable with `LIVEKIT_API_SECRET` (unit test in `backend/tests/test_voice.py`).
2. Voice tool functions (`list_recent`, `rewind`, `confirm_action`) tested against FastAPI `TestClient` / `httpx` mock.
3. `cd web && pnpm build` compiles cleanly with zero TypeScript errors.
4. `cd backend && uv run pytest -q && uv run ruff check strgz tests` — 100% pass.
