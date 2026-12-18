# Brief K — Agent Loop: Proxy Tools Only, From a Trusted Folder (fixes a regression on `main`)

**Owner:** Grok Build Cloud Agent K (runs in parallel with J; J is web-only, so no overlap)
**Skill:** follow `.cursor/skills/strgz-hackathon` (`references/backend.md`).

## Why This Matters
Since PR #5 (Workstream I) every task card on `main` fails with `RuntimeError: Grok CLI exited 1: Error:
max turns reached`. The agent loop is the 30% "agent capability" part of the demo, so this is the most
important fix of the afternoon. Brief I itself contained a wrong assumption (it said `grok inspect` proved
the MCP server loads from an untrusted folder); the facts below were checked live on the operator's laptop
at 14:25–14:30 by reading Grok's own debug log, and the fix was run end to end against the real backend.

## What Was Proven Live
1. **Untrusted folder → no proxy tools.** `run_task_cli` now runs Grok from `tempfile.mkdtemp()`. Grok's log
   for that folder says: `folder untrusted: skipping repo-local (project-scoped) MCP server server=strgz`.
   With no tools, Grok searches until it hits `--max-turns`. (`grok inspect` lists the server anyway, which is
   why the earlier check was misleading.) Passing the config through `GROK_CONFIG_PATH` does not help either:
   the session still starts with `"mcpServers": []`.
2. **`--tools ""` does not disable Grok's built-in tools.** Grok's log (`~/.grok/logs/unified.jsonl`) shows
   the demo agent calling `grep`, `read_file` and `list_dir` on the repository; that is where its replies
   like "The playbook says…" came from, and with `--always-approve` it could also edit files or run commands.
3. **The working combination** (run live on card 6, journal checked afterwards):
   - working directory `<repo>/.scratch/grok-agent/` — a gitignored folder *inside* the repository, which
     Grok trusts because the repository folder is trusted (trust covers subfolders), holding the generated
     `.grok/config.toml` from `write_cli_config` (the deepest config wins, so its `X-Agent = "grok-loop"`
     header applies);
   - `--tools search_tool,use_tool` instead of `--tools ""` (these two meta-tools are how Grok finds and calls
     MCP tools; nothing else is allowed).
   Result: Grok called only `use_tool` (twice), the rows showed agent `grok-loop`, both board rows were green
   with "Undo inferred by Grok", `steps` came back filled, the reply was clean, and a rewind undid both rows
   with the board's re-read matching the snapshots exactly. 48 s for the card.

## Files You Own
`backend/strgz/agent.py`, `backend/tests/test_agent.py`, `docs/task-cards.md`. Do **not** touch `web/`
(agent J), `infer.py` (inference works live as it is), `server.py` or `scripts/`.

## Goals
1. **Workspace inside the repo.** `_cli_workspace()` returns `ROOT / ".scratch" / "grok-agent"` (create it
   with parents; `.scratch/` is already in `.gitignore`). Remove the `tempfile` workspace. Keep
   `write_cli_config` as it is (mode 600, token never logged, `X-Agent = "grok-loop"`), and keep its
   `workspace=` parameter for tests. Update the comments that say "outside the repo".
2. **Only the proxy's tools.** In `run_task_cli`, pass `--tools search_tool,use_tool`. Put the value in a
   module constant (e.g. `CLI_TOOLS = "search_tool,use_tool"`) with a one-line comment saying why `""` is
   not an empty allowlist.
3. **A clear error instead of "max turns reached" when the folder isn't trusted.** Before the first run (and
   cached afterwards), run `grok inspect` with `cwd` set to the workspace and look for the line
   `Project trusted: yes`. If it says `no`, raise `RuntimeError("Grok does not trust this repository yet: run
   grok once in the repo folder and accept the trust prompt")`. Don't fail if `grok inspect` itself errors;
   just skip the check.
4. **Docs.** In `docs/task-cards.md`, one short paragraph under "Run them": the agent loop runs Grok from
   `.scratch/grok-agent/` with only the proxy's tools (`search_tool`, `use_tool`), and needs the repository
   to be trusted in Grok once.

## Tests (each must fail without its fix)
- Replace `test_cli_config_is_outside_repo_mode_600_and_labels_grok_loop`: the specified behaviour changed
  (the folder must now be inside the repo, under `.scratch/`). New test: `agent._cli_workspace()` resolves
  to `ROOT / ".scratch" / "grok-agent"`, `.gitignore` contains a line `.scratch/`, and the written config
  still has mode 600, the bearer token and `X-Agent = "grok-loop"`.
- `run_task_cli` passes `--tools` followed by exactly `search_tool,use_tool`, and never `""` (patch
  `asyncio.create_subprocess_exec`, as `test_run_task_cli_fills_steps_from_journal` already does, and assert
  on the argument list and on `cwd`).
- The trust check: with a fake `grok inspect` that prints `Project trusted: no`, `run_task_cli` raises the
  RuntimeError above without starting the agent subprocess; with `yes` it proceeds.

## Verification Gate (must pass before opening the PR)
1. `cd backend && uv run pytest -q` is green (no test skipped or weakened to get there).
2. `cd backend && uv run ruff check .` is clean.
3. `grep -n 'mkdtemp' backend/strgz/agent.py` prints nothing; `grep -n '"--tools", ""' backend/strgz/agent.py`
   prints nothing.
4. The PR description says plainly that you could not run the live card (cloud agents have no Grok sign-in
   or real accounts); the operator reruns cards 4 and 6 live right after merging.
5. PR title starts with `Workstream K:`.
