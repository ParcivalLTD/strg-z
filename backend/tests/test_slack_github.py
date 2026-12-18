"""Slack + GitHub wrappers: forward → rewind → re-read, conflict check, live smoke."""

from __future__ import annotations

import itertools
from typing import Any

import pytest

from strgz.config import Settings
from strgz.effects import ABSENT
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import github, slack

# --- fakes ---------------------------------------------------------------------------------------

class FakeSlackResponse(dict):
    """Dict that also exposes Slack SDK's .data attribute."""

    @property
    def data(self):
        return self


class FakeSlack:
    def __init__(self) -> None:
        self.channels = [{"id": "C01TEAM", "name": "team"}]
        self.messages: dict[tuple[str, str], dict] = {}
        self._ts = itertools.count(1)

    async def conversations_list(self, **kwargs):
        return FakeSlackResponse(channels=self.channels, response_metadata={})

    async def chat_postMessage(self, *, channel: str, text: str, **_):
        ts = f"1000000.{next(self._ts):06d}"
        self.messages[(channel, ts)] = {"ts": ts, "text": text}
        return FakeSlackResponse(ok=True, channel=channel, ts=ts)

    async def chat_update(self, *, channel: str, ts: str, text: str, **_):
        self.messages[(channel, ts)] = {"ts": ts, "text": text}
        return FakeSlackResponse(ok=True, channel=channel, ts=ts, text=text)

    async def chat_delete(self, *, channel: str, ts: str, **_):
        self.messages.pop((channel, ts), None)
        return FakeSlackResponse(ok=True, channel=channel, ts=ts)

    async def conversations_history(self, *, channel: str, latest: str, oldest: str, **_):
        msg = self.messages.get((channel, latest))
        return FakeSlackResponse(ok=True, messages=[msg] if msg else [])


class FakeResponse:
    def __init__(self, status_code: int, payload: Any = None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}: {self._payload}")


class FakeGitHub:
    """Minimal in-memory GitHub REST + GraphQL for the wrapper's routes."""

    def __init__(self, repo: str = "owner/repo", default_branch: str = "main"):
        self.repo = repo
        self.default_branch = default_branch
        self.refs: dict[str, str] = {default_branch: "aaa111"}
        self.files: dict[tuple[str, str], dict] = {}  # (branch, path) -> {sha, content}
        self.issues: dict[int, dict] = {}
        self._n = itertools.count(1)
        self._blob = itertools.count(1)
        self._commit = itertools.count(1)

    def _sha(self, prefix: str) -> str:
        return f"{prefix}{next(self._commit):04d}"

    async def get(self, url: str, params: dict | None = None, **_):
        path = url.split("?")[0]
        if "/git/ref/heads/" in path:
            branch = path.rsplit("/", 1)[-1]
            if branch not in self.refs:
                return FakeResponse(404)
            return FakeResponse(200, {"object": {"sha": self.refs[branch]}})
        if "/contents/" in path:
            file_path = path.split("/contents/", 1)[1]
            br = (params or {}).get("ref", self.default_branch)
            key = (br, file_path)
            if key not in self.files:
                return FakeResponse(404)
            return FakeResponse(200, {"sha": self.files[key]["sha"], "content": self.files[key]["content"]})
        if "/issues/" in path:
            number = int(path.rsplit("/", 1)[-1])
            issue = self.issues.get(number)
            if not issue:
                return FakeResponse(404)
            return FakeResponse(200, issue)
        return FakeResponse(404, {"message": f"unhandled GET {path}"})

    async def put(self, url: str, json: dict | None = None, **_):
        path = url.split("/contents/", 1)[1]
        br = json["branch"]
        content = json["content"]
        blob_sha = f"blob{next(self._blob):04d}"
        commit_sha = self._sha("ccc")
        self.files[(br, path)] = {"sha": blob_sha, "content": content}
        self.refs[br] = commit_sha
        return FakeResponse(200, {
            "content": {"html_url": f"https://github.com/{self.repo}/blob/{br}/{path}", "sha": blob_sha},
            "commit": {"sha": commit_sha},
        })

    async def post(self, url: str, json: dict | None = None, headers: dict | None = None, **_):
        if url.endswith("/git/refs") or url == f"/repos/{self.repo}/git/refs":
            ref = json["ref"]
            branch = ref.removeprefix("refs/heads/")
            self.refs[branch] = json["sha"]
            return FakeResponse(201, {"ref": ref, "object": {"sha": json["sha"]}})
        if url.endswith("/issues") or url == f"/repos/{self.repo}/issues":
            n = next(self._n)
            issue = {
                "number": n,
                "node_id": f"I_kw{n}",
                "title": json["title"],
                "body": json.get("body", ""),
                "state": "open",
                "html_url": f"https://github.com/{self.repo}/issues/{n}",
            }
            self.issues[n] = issue
            return FakeResponse(201, issue)
        if url.rstrip("/").endswith("/graphql") or url == "/graphql":
            node_id = json["variables"]["id"]
            for n, issue in list(self.issues.items()):
                if issue["node_id"] == node_id:
                    del self.issues[n]
                    return FakeResponse(200, {"data": {"deleteIssue": {"clientMutationId": None}}})
            return FakeResponse(200, {"errors": [{"message": f"issue {node_id} not found"}]})
        return FakeResponse(404, {"message": f"unhandled POST {url}"})

    async def patch(self, url: str, json: dict | None = None, **_):
        if "/git/refs/heads/" in url:
            branch = url.rsplit("/", 1)[-1]
            if branch not in self.refs:
                return FakeResponse(404)
            self.refs[branch] = json["sha"]
            return FakeResponse(200, {"object": {"sha": json["sha"]}})
        if "/issues/" in url:
            number = int(url.rsplit("/", 1)[-1])
            if number not in self.issues:
                return FakeResponse(404)
            self.issues[number]["state"] = json.get("state", self.issues[number]["state"])
            return FakeResponse(200, self.issues[number])
        return FakeResponse(404, {"message": f"unhandled PATCH {url}"})

    async def delete(self, url: str, **_):
        if "/git/refs/heads/" in url:
            branch = url.rsplit("/", 1)[-1]
            if branch not in self.refs:
                return FakeResponse(404)
            del self.refs[branch]
            return FakeResponse(204)
        return FakeResponse(404)


# --- fixtures ------------------------------------------------------------------------------------

@pytest.fixture
def fake_slack():
    return FakeSlack()


@pytest.fixture
def fake_gh():
    return FakeGitHub()


@pytest.fixture
def world(tmp_path, fake_slack, fake_gh, monkeypatch):
    slack._channel_cache.clear()
    monkeypatch.setattr(slack, "_client", fake_slack)
    monkeypatch.setattr(github, "_client", fake_gh)
    monkeypatch.setattr(github.settings, "github_token", "ghp-test")
    monkeypatch.setattr(github.settings, "github_repo", "owner/repo")
    monkeypatch.setattr(github.settings, "github_branch", "main")
    monkeypatch.setattr(github.settings, "github_admin_token", "ghp-admin")
    monkeypatch.setattr(slack.settings, "slack_bot_token", "xoxb-test")
    monkeypatch.setattr(slack.settings, "slack_channel", "#team")
    # Keep other real wrappers from mounting into this world
    monkeypatch.setattr("strgz.services.calendar.configured", lambda: False, raising=False)
    monkeypatch.setattr("strgz.services.gmail.configured", lambda: False, raising=False)
    monkeypatch.setattr("strgz.services.mailpit.configured", lambda: False, raising=False)
    cfg = Settings(
        _env_file=None,
        strgz_db=str(tmp_path / "j.sqlite"),
        strgz_demo=False,
        strgz_hold_seconds=30,
        slack_bot_token="xoxb-test",
        slack_channel="#team",
        github_token="ghp-test",
        github_repo="owner/repo",
        github_branch="main",
        github_admin_token="ghp-admin",
    )
    w = build_world(cfg)
    assert "slack" in w.mounted and "github" in w.mounted
    return w


async def act(w, ns: str, tool: str, **args):
    token = current_agent.set("test")
    try:
        return (await w.mcp.call_tool(f"{ns}_{tool}", args)).structured_content
    finally:
        current_agent.reset(token)


# --- contract ------------------------------------------------------------------------------------

def test_undo_side_tools_not_in_effects_or_reads():
    assert "delete_message" not in slack.EFFECTS and "delete_message" not in slack.READS
    for name in ("reset_branch", "delete_branch", "delete_issue", "close_issue"):
        assert name not in github.EFFECTS and name not in github.READS
    assert slack.READS == {"get_message"}
    assert github.READS == {"get_branch_sha", "get_issue"}


# --- slack ---------------------------------------------------------------------------------------

async def test_slack_post_rewind_absent(world, fake_slack):
    msg = await act(world, "slack", "post_message", text="hello", channel="#team")
    assert msg["channel"] == "C01TEAM"
    assert (msg["channel"], msg["ts"]) in fake_slack.messages

    [row] = await world.engine.rewind(0)

    assert row["status"] == "undone" and row["verify"]["ok"]
    assert fake_slack.messages == {}
    assert await act(world, "slack", "get_message", channel=msg["channel"], ts=msg["ts"]) == ABSENT


async def test_slack_edit_rewind_restores_text(world, fake_slack):
    msg = await act(world, "slack", "post_message", text="v1")
    posted = world.journal.all()[0]["id"]
    await act(world, "slack", "edit_message", channel=msg["channel"], ts=msg["ts"], text="v2")
    assert fake_slack.messages[(msg["channel"], msg["ts"])]["text"] == "v2"

    await world.engine.rewind(posted)

    assert fake_slack.messages[(msg["channel"], msg["ts"])]["text"] == "v1"
    assert world.journal.all()[-1]["status"] == "undone"


async def test_slack_post_conflict_when_person_edits(world, fake_slack):
    msg = await act(world, "slack", "post_message", text="agent text")
    fake_slack.messages[(msg["channel"], msg["ts"])]["text"] = "human edit"

    [row] = await world.engine.rewind(0)

    assert row["status"] == "conflict"
    assert (msg["channel"], msg["ts"]) in fake_slack.messages


# --- github --------------------------------------------------------------------------------------

async def test_github_create_branch_and_push_rewind(world, fake_gh):
    main_sha = fake_gh.refs["main"]
    br = await act(world, "github", "create_branch", branch="feat-x")
    assert br["branch"] == "feat-x" and "feat-x" in fake_gh.refs

    pushed = await act(
        world, "github", "push_file",
        path="notes/hi.txt", content="hi", message="add hi", branch="feat-x",
    )
    assert pushed["commit_sha"] == fake_gh.refs["feat-x"]
    assert fake_gh.refs["main"] == main_sha

    results = await world.engine.rewind(0)

    assert [r["status"] for r in results] == ["undone", "undone"]
    assert "feat-x" not in fake_gh.refs
    assert fake_gh.refs["main"] == main_sha
    assert await act(world, "github", "get_branch_sha", branch="feat-x") == ABSENT


async def test_github_push_conflict_when_sha_moves(world, fake_gh):
    await act(world, "github", "create_branch", branch="feat-y")
    created = world.journal.all()[0]["id"]
    await act(
        world, "github", "push_file",
        path="a.txt", content="a", message="a", branch="feat-y",
    )
    fake_gh.refs["feat-y"] = "someoneelse999"

    results = await world.engine.rewind(created)

    assert results[0]["status"] == "conflict"
    assert results[0]["tool"] == "github_push_file"


async def test_github_open_issue_green_delete_with_admin(world, fake_gh):
    issue = await act(world, "github", "open_issue", title="Bug", body="x")
    assert issue["number"] in fake_gh.issues
    row = world.journal.all()[0]
    assert row["colour"] == "green"

    [undone] = await world.engine.rewind(0)

    assert undone["status"] == "undone"
    assert issue["number"] not in fake_gh.issues
    assert await act(world, "github", "get_issue", number=issue["number"]) == ABSENT


async def test_github_open_issue_amber_close_without_admin(tmp_path, fake_slack, fake_gh, monkeypatch):
    slack._channel_cache.clear()
    monkeypatch.setattr(slack, "_client", fake_slack)
    monkeypatch.setattr(github, "_client", fake_gh)
    monkeypatch.setattr(github.settings, "github_token", "ghp-test")
    monkeypatch.setattr(github.settings, "github_repo", "owner/repo")
    monkeypatch.setattr(github.settings, "github_branch", "main")
    monkeypatch.setattr(github.settings, "github_admin_token", "")
    monkeypatch.setattr(slack.settings, "slack_bot_token", "xoxb-test")
    cfg = Settings(
        _env_file=None,
        strgz_db=str(tmp_path / "j.sqlite"),
        strgz_demo=False,
        slack_bot_token="xoxb-test",
        github_token="ghp-test",
        github_repo="owner/repo",
        github_branch="main",
        github_admin_token="",
    )
    w = build_world(cfg)

    issue = await act(w, "github", "open_issue", title="Amber")
    row = w.journal.all()[0]
    assert row["colour"] == "amber"
    assert "admin token" in (row["note"] or "")

    [undone] = await w.engine.rewind(0)

    assert undone["status"] == "undone"
    assert fake_gh.issues[issue["number"]]["state"] == "closed"
    got = await act(w, "github", "get_issue", number=issue["number"])
    assert got == {"exists": True, "state": "closed", "title": "Amber"}


async def test_delete_branch_refuses_default(world):
    with pytest.raises(Exception):  # noqa: B017 — ToolError or RuntimeError from MCP
        await act(world, "github", "delete_branch", branch="main")


# --- live smoke ----------------------------------------------------------------------------------

async def test_live_github_smoke(tmp_path):
    """Create branch + push on the real sandbox repo, rewind both, leave main untouched."""
    github._client = None  # force a fresh client with .env credentials
    cfg = Settings(strgz_db=str(tmp_path / "j.sqlite"), strgz_demo=False)
    if not (cfg.github_token and cfg.github_repo):
        pytest.skip("GITHUB_TOKEN / GITHUB_REPO not configured")

    # Align module settings used inside EFFECTS (open_issue colour) with loaded cfg
    github.settings.github_token = cfg.github_token
    github.settings.github_repo = cfg.github_repo
    github.settings.github_branch = cfg.github_branch
    github.settings.github_admin_token = cfg.github_admin_token

    w = build_world(cfg)
    assert "github" in w.mounted

    branch = "test-strgz-smoke"
    # Clean leftovers via direct calls so undo-side tools are not journaled
    existing = await github.get_branch_sha(branch)
    if existing.get("exists"):
        await github.delete_branch(branch)

    main_before = await act(w, "github", "get_branch_sha", branch=cfg.github_branch)
    assert main_before["exists"]

    try:
        await act(w, "github", "create_branch", branch=branch)
        await act(
            w, "github", "push_file",
            path="strgz-smoke.txt",
            content="smoke from strgz",
            message="strgz smoke test",
            branch=branch,
        )
        results = await w.engine.rewind(0)
        assert [r["status"] for r in results] == ["undone", "undone"], results

        main_after = await act(w, "github", "get_branch_sha", branch=cfg.github_branch)
        assert main_after == main_before
        assert await act(w, "github", "get_branch_sha", branch=branch) == ABSENT
    finally:
        left = await github.get_branch_sha(branch)
        if left.get("exists"):
            await github.delete_branch(branch)
        if github._client is not None:
            await github._client.aclose()
            github._client = None
