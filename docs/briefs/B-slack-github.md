# Brief B — Slack & GitHub Service Wrappers

**Branch:** `feat/slack-github`
**Owner:** Grok Build Agent B (parallel with A, C, D)

## Goal
Implement real `FastMCP` service wrappers matching `backend/strgz/effects.py` and template `backend/strgz/services/demo.py`:
1. `backend/strgz/services/slack.py` — Slack Web API (`slack-sdk`, `AsyncWebClient`)
2. `backend/strgz/services/github.py` — GitHub REST + GraphQL API (`httpx.AsyncClient`), already configured in `.env` against real sandbox repo `ParcivalLTD/strgz-demo-sandbox`!

## Strict Contract (`backend/strgz/effects.py`)
- Expose `mcp = FastMCP(...)`, `EFFECTS`, `READS`, `configured() -> bool`.
- Read tools return **normalised stable dicts** (only stable fields) or `ABSENT` (`{"exists": False}`).
- Undo-side tools (`delete_message`, `reset_branch`, `delete_branch`, `delete_issue`, `close_issue`) must NOT be in `EFFECTS` or `READS`.
- Do NOT modify `engine.py`, `journal.py`, or `effects.py`.

## Required Tools & Undo Plans

### 1. `services/slack.py` (`configured()` checks `bool(settings.slack_bot_token)`)
- Resolve channel name (e.g. `#team`) to channel ID automatically via `conversations_list` (cached) if not already starting with `C`/`G`.
- `post_message(text: str, channel: str | None = None) -> dict`: calls `chat_postMessage`, returns `{"channel": ch_id, "ts": ts, "text": text}`.
  - `UndoPlan`: **green**, `undo=Call("delete_message", {"channel": ch_id, "ts": ts})`, `read=Call("get_message", {"channel": ch_id, "ts": ts})`, `expect=ABSENT`.
- `edit_message(channel: str, ts: str, text: str) -> dict`:
  - `read_before` snapshots `get_message(channel, ts)` → **green**, undo calls `edit_message` back to `before["text"]`, `expect=None` (uses `before`).
- `delete_message(channel: str, ts: str) -> dict` (undo-side only, calls `chat_delete`).
- `get_message(channel: str, ts: str) -> dict` (in `READS`): calls `conversations_history(channel=channel, latest=ts, oldest=ts, inclusive=True, limit=1)`, returns `{"exists": True, "text": msg["text"]}` if exact `ts` matches, else `ABSENT`.

### 2. `services/github.py` (`configured()` checks `bool(settings.github_token and settings.github_repo)`)
Uses `settings.github_repo` (`ParcivalLTD/strgz-demo-sandbox`), `settings.github_branch` (`main`), `settings.github_token`, and optional `settings.github_admin_token`.
- `push_file(path: str, content: str, message: str, branch: str | None = None) -> dict`:
  - `read_before` snapshots `get_branch_sha(branch)` (`{"exists": True, "sha": old_sha}`).
  - Commits file via GitHub Contents API (`PUT /repos/{repo}/contents/{path}`, fetching existing file SHA first if updating), returns `{"branch": br, "path": path, "commit_sha": new_sha, "url": html_url}`.
  - `UndoPlan`: **green**, `undo=Call("reset_branch", {"branch": br, "sha": before["sha"]})`, `read=Call("get_branch_sha", {"branch": br})`, `expect=None` (uses `before`, which forces conflict check if someone else pushed after the agent!).
- `create_branch(branch: str, from_branch: str | None = None) -> dict`:
  - Creates ref `refs/heads/{branch}` from `from_branch` HEAD → **green**, `undo=Call("delete_branch", {"branch": branch})`, `read=Call("get_branch_sha", {"branch": branch})`, `expect=ABSENT`.
- `open_issue(title: str, body: str = "") -> dict`:
  - Opens issue via REST `POST /repos/{repo}/issues` → returns `{"number": n, "node_id": node_id, "title": title, "url": html_url}`.
  - If `settings.github_admin_token` is set: **green**, `undo=Call("delete_issue", {"node_id": node_id})` (GraphQL `deleteIssue`), `read=Call("get_issue", {"number": n})`, `expect=ABSENT`.
  - Otherwise: **amber** (`note="Closed issue (admin token needed to hard-delete)"`), `undo=Call("close_issue", {"number": n})`, `read=Call("get_issue", {"number": n})`, `expect={"exists": True, "state": "closed", "title": title}`.
- Undo-side tools: `reset_branch(branch, sha)` (`PATCH /repos/{repo}/git/refs/heads/{branch}` with `{"sha": sha, "force": True}`), `delete_branch(branch)` (`DELETE /repos/{repo}/git/refs/heads/{branch}` — refuse deleting default branch!), `delete_issue(node_id)`, `close_issue(number)`.
- Read tools (in `READS`):
  - `get_branch_sha(branch: str) -> dict` → `{"exists": True, "sha": sha}` or `ABSENT`.
  - `get_issue(number: int) -> dict` → `{"exists": True, "state": state, "title": title}` or `ABSENT` (404/410 = `ABSENT`).

## Verification Gate (Must Pass Before Finishing)
1. Write `backend/tests/test_slack_github.py` testing all forward → rewind → re-read + `UNDO_CONFLICT` paths with mocked HTTP/Slack clients.
2. ALSO run one live smoke test against real `ParcivalLTD/strgz-demo-sandbox` (using `.env` `GITHUB_TOKEN`): create branch `test-strgz-smoke`, push a file, rewind both, verify `main` SHA untouched and smoke branch deleted!
3. Run `cd backend && uv run pytest -q && uv run ruff check strgz tests` — 100% pass.
