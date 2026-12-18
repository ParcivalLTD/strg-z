# Brief I — Fixes From the Live Run on Real Apps (14:00)

**Owner:** Grok Build Cloud Agent I (wave 3; runs in parallel with F, G and H)
**Skill:** follow `.cursor/skills/strgz-hackathon` (`references/backend.md`).

## What the live run showed
Cards 1, 4 and 6 were run through `POST /api/agent/run` against the real apps (Grok CLI path, no
`XAI_API_KEY`), followed by the two-minute holds expiring and `POST /api/rewind {"to_id": 0}`:
- Calendar ×2, Slack, Stripe and Gmail all worked; the rewind took 6 s and every re-read verified.
- **Card 6 failed:** both board rows ended red with `No undo: Grok couldn't plan a read (Grok CLI exited 1:
  Error: max turns reached)`.
- Grok's reply to card 4 started with "The playbook says email stays on hold…" and "I'll match the offsite
  task card": the demo agent reads this repo's project skill and docs while acting.
- Every row shows agent `agent` instead of `grok-loop`.

## Files You Own
`backend/strgz/infer.py`, `backend/strgz/agent.py`, their tests (`tests/test_infer.py`, `tests/test_agent.py`),
`docs/task-cards.md`, and the `/api/agent/*` and card-6 lines of `docs/api.md`. Do **not** touch
`server.py`, `services/demo.py`, `web/`, `scripts/` or `README.md` (F, G and H own them).

## Goals
1. **Unknown-tool inference must work through the Grok CLI (the creativity showcase).**
   Cause, reproduced by hand: `grok_cli_brain` in `infer.py` runs `grok -p … --max-turns 1` with no `cwd`, so
   it inherits the backend's working directory inside the repo. There Grok sees the project skill, the docs
   and the `strgz` MCP server from the repo's `.grok/config.toml`, and spends its single turn trying to look
   things up. The same question asked from an empty folder came straight back as
   `{"read": {"tool": "board_list_cards", "args": {}}, "undo": {"tool": "board_delete_card", …}}`.
   Fix: run the inference subprocess with `cwd` set to an empty temporary directory **outside the repo**
   (grok also searches parent folders for repo-level config), created once and reused. It needs no tools at
   all. Keep `--max-turns 1`; it is correct once nothing tempts Grok to call a tool.
2. **The agent loop acts as a plain agent, labelled `grok-loop`.**
   `run_task_cli` in `agent.py` runs from the repo root (`cwd=ROOT`) to pick up `.grok/config.toml`. That
   file is gitignored and local, and it also loads the project skill into the demo agent. Instead, generate
   at runtime a temporary directory outside the repo containing only `.grok/config.toml` with:
   ```toml
   [mcp_servers.strgz]
   url = "<the proxy's /mcp URL, default http://127.0.0.1:8000/mcp>"
   enabled = true
   [mcp_servers.strgz.headers]
   Authorization = "Bearer <STRGZ_CONNECTOR_TOKEN from Settings, if set>"
   X-Agent = "grok-loop"
   ```
   Verified by hand: `grok inspect` in such a folder lists `strgz (http) project config` even though the
   folder is untrusted, and loads no project skills. The engine reads `x-agent` from the HTTP headers
   (`engine.py`, `current_agent`), so rows will show `grok-loop`. Write the file with mode 600, never log
   the token, and keep it out of the repo.
3. **Steps on the CLI path.** `POST /api/agent/run` with `"wait": true` returns `"steps": []` on the CLI
   path. Fill `steps` from the journal rows created during the run (actions with agent `grok-loop` and an
   id above the newest id before the run started), as `{tool, args, ok, result}`.
4. **Docs match the code.** `docs/task-cards.md` card 6 and `docs/api.md` still say inference and the
   agent need `XAI_API_KEY`; both work through the signed-in Grok CLI now. Say so.

## Verification Gate (must pass before opening the PR)
1. `cd backend && uv run pytest -q` is green, with new tests that pin each fix and fail without it:
   - the inference subprocess is started with a `cwd` that is not inside the repository (patch
     `asyncio.create_subprocess_exec` and assert on the `cwd` keyword);
   - the agent-loop config file contains `X-Agent = "grok-loop"`, lives outside the repository, and has
     mode 600;
   - `steps` is filled from the journal on the CLI path.
2. `cd backend && uv run ruff check .` is clean.
3. The PR description says which of the above you could not run live (cloud agents have no Grok sign-in or
   real accounts); the operator will rerun card 6 and card 4 live after merging.
4. PR title starts with `Workstream I:`.
