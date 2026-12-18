# Brief D — Grok Build CLI Agent Loop, Task Cards & Unknown-Tool Undo Inference (Zero `XAI_API_KEY`)

**Branch:** `feat/agent-and-infer`
**Owner:** Grok Build Agent D (parallel with A, B, C)

## Critical Context: NO `XAI_API_KEY`!
We do NOT have a standalone `XAI_API_KEY`. Instead, `/usr/bin/grok` (**Grok Build CLI 1.0.104**) is installed and signed in on the hackathon Grok Build credits, and `.grok/config.toml` points `strgz` at `http://127.0.0.1:8000/mcp`.
- If `XAI_API_KEY` IS set in `.env`, you may optionally support it, **but the default path MUST work with zero `XAI_API_KEY`** by invoking `/usr/bin/grok` headlessly!

## Goals
1. **`backend/strgz/agent.py` + `POST /api/agent/run`:**
   - Runs a task prompt through **Grok Build CLI** connected to our Strg+Z MCP server:
     `grok -p "<prompt>" --always-approve --no-memory --disable-web-search --tools "" --output-format json --max-turns 8`
     *(Passing `--tools ""` removes Grok's built-in bash/file tools so Grok ONLY executes our Strg+Z MCP tools! Pass `cwd=ROOT` so `.grok/config.toml` is discovered.)*
   - Expose `POST /api/agent/run` (`{"prompt": "...", "card_id": "..."}`) and `GET /api/agent/cards` on `server.py` (with a clean task-card launcher bar in the UI or via API so judges can pick 4 of 6 cards and watch Grok execute them live across mounted services!).
   - Also publish an SSE event `agent_status` (`{"state": "running"|"done"|"error", "prompt": ..., "summary": ...}`) on `w.bus`.
2. **`docs/task-cards.md`:**
   - Write 6 crisp judge task cards (including at least 2 **multi-step** cards that chain 2–3 tools across services, e.g. *"Push the hotfix note to GitHub, announce it in chat, and email Anna the link"* and *"Schedule Coffee with Anna tomorrow at 09:00, authorise €20 for Muster GmbH, and post the confirmation in #team"*).
   - Cards must gracefully use whichever services are mounted (`github`, `mailpit`/`gmail`, `calendar`, `slack`, `stripe`, or `demo`).
3. **`backend/strgz/infer.py` + Unknown-Tool Undo Inference + Unseen Third-Party MCP Demo Service:**
   - Wire into `Engine.handle()` (lines 80–86 of `backend/strgz/engine.py`) when `self.registry.get(name) is None`:
     1. Inspect all tools currently registered on `self.mcp` under the same namespace prefix as `name` (collect their names, descriptions, and JSON input schemas).
     2. Call `grok -p "<inference prompt>" --json-schema '<SCHEMA>' --tools "" --no-memory --disable-web-search --max-turns 1 --output-format json` (with a 15s timeout and deterministic heuristic fallback if CLI unavailable in offline tests) to infer:
        - `read_tool`: partner read tool name (or null)
        - `read_args_from_result`: mapping of read-tool arg name → key in forward result/args
        - `reverse_tool`: partner undo/delete/restore tool name (or null)
        - `reverse_args_from_result`: mapping of reverse-tool arg name → key in forward result/args
        - `expect_absent`: bool (`true` if reverse deletes the object, `false` if it restores `before`)
        - `colour`: `"green"` | `"amber"` | `"red"`
        - `reason`: 1-line explanation shown in `note`
     3. Cache inferred specs per tool name in memory so repeat calls are instant.
     4. Call `read_tool` before/after when applicable, log the inferred `UndoPlan` with `service="unknown"` and `note="Inferred by Grok: <reason>"`.
     5. On rewind, run `reverse_tool` and **re-read to verify** — ONLY mark `undone` (green) if the post-undo re-read matches expected state; otherwise mark `failed` (red) with exact diff!
   - Add a tiny self-contained **"third-party" MCP server** `backend/strgz/services/notes_external.py` (representing an unseen external MCP server: has `create_note`, `get_note`, `delete_note`, `list_notes` — **deliberately NO `EFFECTS` and NO `READS` exported!**) mounted under namespace `notes` so judges can see real unknown-tool inference live with zero hardcoded undo handler!

## Verification Gate (Must Pass Before Finishing)
Write `backend/tests/test_agent_and_infer.py`:
1. Calling `notes_create_note` (no `EFFECTS` registered!) invokes `infer.py` (mocked subprocess returning JSON schema output), attaches inferred `notes_delete_note` + `notes_get_note`, rewinds it, verifies `get_note` matches `{"exists": False}`, and transitions row to `undone` (green)!
2. If inferred undo fails to actually clear the state on re-read, row transitions to `failed` (red, never falsely green!).
3. `POST /api/agent/cards` returns all 6 cards; `agent.py` cleanly parses `grok -p ... --output-format json` output and handles non-zero exit gracefully.
4. Run `cd backend && uv run pytest -q && uv run ruff check strgz tests` — 100% pass.
