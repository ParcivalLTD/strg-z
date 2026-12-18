"""The Grok agent loop as an MCP client: cards parse, tool calls land on the timeline, over HTTP too.

The model is scripted here; tests/test_live_grok.py runs the same cards against real Grok.
"""

import json
import socket
import stat
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
import uvicorn
from fastapi.testclient import TestClient
from fastmcp import Client
from mcp.shared.exceptions import MCPError

from strgz import agent
from strgz.config import ROOT, Settings
from strgz.engine import current_agent
from strgz.journal import Bus, Journal
from strgz.server import build_world, create_app
from strgz.services import demo
from strgz.thirdparty import board

OFFSITE = [
    ("demo_create_event", {"title": "Team offsite", "when": "next Friday 10:00"}),
    ("demo_post_message", {"channel": "#team", "text": "Offsite booked for next Friday 10:00"}),
    ("demo_charge", {"amount_eur": 150.0, "customer": "Muster GmbH"}),
    ("demo_send_email", {"to": "anna@example.com", "subject": "Offsite plan", "body": "..."}),
]


class ScriptedGrok:
    """OpenAI-compatible stand-in: each turn is a list of (tool, args) calls, or the final reply text."""

    def __init__(self, *turns):
        self.turns, self.requests = list(turns), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    async def create(self, model, messages, tools):
        self.requests.append({"messages": [dict(m) for m in messages], "tools": tools})
        turn = self.turns.pop(0)
        if isinstance(turn, str):
            msg = SimpleNamespace(content=turn, tool_calls=None)
        else:
            msg = SimpleNamespace(content=None, tool_calls=[
                SimpleNamespace(id=f"call_{i}", function=SimpleNamespace(name=t, arguments=json.dumps(a)))
                for i, (t, a) in enumerate(turn)])
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


def cfg_for(tmp_path, **kw) -> Settings:
    return Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), strgz_demo=True, strgz_board=True,
                    strgz_hold_seconds=30, xai_api_key="", **kw)


@pytest.fixture
def world(tmp_path):
    demo.reset()
    board.reset()
    return build_world(cfg_for(tmp_path))


def test_seven_cards_one_multi_step():
    cards = agent.load_cards()
    assert [c.n for c in cards] == [1, 2, 3, 4, 5, 6, 7]
    assert all(c.title and len(c.prompt) > 20 for c in cards)
    offsite = agent.card(4).prompt
    assert all(w in offsite for w in ("calendar", "#team", "charge", "email"))
    assert "board" in agent.card(6).prompt


async def test_multi_step_card_lands_every_step_on_the_timeline(world):
    llm = ScriptedGrok(OFFSITE[:2], OFFSITE[2:], "Booked, posted, charged the deposit and emailed Anna.")
    token = current_agent.set(agent.AGENT)
    try:
        async with Client(world.mcp) as client:
            run = await agent.run_task(agent.card(4).prompt, client, llm, "grok-test")
    finally:
        current_agent.reset(token)

    assert [s.tool for s in run.steps] == [t for t, _ in OFFSITE] and all(s.ok for s in run.steps)
    assert run.reply.startswith("Booked")
    rows = world.journal.all()
    assert [(r["agent"], r["tool"]) for r in rows] == [("grok-loop", t) for t, _ in OFFSITE]
    assert [r["status"] for r in rows] == ["done", "done", "done", "held"]

    tool_names = {t["function"]["name"] for t in llm.requests[0]["tools"]}
    assert {"demo_create_event", "board_create_card"} <= tool_names
    fed_back = [m for m in llm.requests[1]["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in fed_back] == ["call_0", "call_1"]
    assert json.loads(fed_back[0]["content"])["title"] == "Team offsite"

    results = await world.engine.rewind(0)
    assert all(r["status"] == "undone" for r in results)


async def test_tool_errors_go_back_to_grok_and_the_loop_carries_on(world):
    llm = ScriptedGrok([("demo_rename_event", {"event_id": "nope", "title": "x"})],
                       [("demo_post_message", {"channel": "#team", "text": "couldn't find it"})],
                       "Couldn't find that event, told the team.")
    async with Client(world.mcp) as client:
        run = await agent.run_task("rename it", client, llm, "grok-test")

    assert [s.ok for s in run.steps] == [False, True]
    assert run.steps[0].result.startswith("Error")
    assert llm.requests[1]["messages"][-1]["content"].startswith("Error")


async def test_loop_stops_after_max_steps(world):
    llm = ScriptedGrok(*[[("demo_get_event", {"event_id": "x"})]] * 3)
    async with Client(world.mcp) as client:
        run = await agent.run_task("loop", client, llm, "grok-test", max_steps=3)
    assert len(run.steps) == 3 and run.reply.startswith("Stopped")


@pytest.fixture
def http_server(tmp_path):
    demo.reset()
    board.reset()
    app = create_app(cfg_for(tmp_path, strgz_connector_token="s3cret"))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    yield app.state.world, f"http://127.0.0.1:{port}/mcp"
    server.should_exit = True
    thread.join(5)


async def test_grok_calls_tools_through_the_mcp_endpoint(http_server):
    world, url = http_server
    llm = ScriptedGrok([("demo_post_message", {"channel": "#team", "text": "Stand-up: shipped"})], "Posted.")

    async with agent.connect(url, "s3cret") as client:
        run = await agent.run_task(agent.card(2).prompt, client, llm, "grok-test")

    assert run.steps[0].ok
    [row] = world.journal.all()
    assert (row["agent"], row["tool"], row["status"]) == ("grok-loop", "demo_post_message", "done")


async def test_mcp_endpoint_rejects_a_missing_token(http_server):
    _, url = http_server
    with pytest.raises(MCPError):
        async with agent.connect(url) as client:
            await client.list_tools()


def test_api_runs_a_card_and_lists_cards(tmp_path):
    demo.reset()
    app = create_app(cfg_for(tmp_path))
    with TestClient(app) as http:
        assert http.post("/api/agent/run", json={"card": 2}).status_code == 503

        app.state.world.llm = ScriptedGrok([("demo_post_message", {"channel": "#team", "text": "hi"})], "Posted.")
        cards = http.get("/api/agent/cards").json()
        assert len(cards["cards"]) == 7 and cards["ready"] is True

        r = http.post("/api/agent/run", json={"card": 2, "wait": True}).json()
        assert r["state"] == "finished" and r["reply"] == "Posted." and r["steps"][0]["ok"]
        [row] = http.get("/api/actions").json()["actions"]
        assert (row["agent"], row["tool"]) == ("grok-loop", "demo_post_message")

        assert http.post("/api/agent/run", json={"card": 99}).status_code == 404
        assert http.post("/api/agent/run", json={}).status_code == 400


def test_cli_workspace_is_inside_repo_scratch_mode_600_and_labels_grok_loop():
    agent._CLI_WORKSPACE = None
    ws = agent._cli_workspace()
    assert ws.resolve() == (ROOT / ".scratch" / "grok-agent").resolve()
    assert any(line.strip() == ".scratch/" for line in (ROOT / ".gitignore").read_text().splitlines())
    path = agent.write_cli_config("http://127.0.0.1:8000/mcp", token="s3cret", workspace=ws)
    text = path.read_text()
    assert 'X-Agent = "grok-loop"' in text
    assert 'Authorization = "Bearer s3cret"' in text
    assert 'url = "http://127.0.0.1:8000/mcp"' in text
    assert path.stat().st_mode & 0o777 == stat.S_IRUSR | stat.S_IWUSR


async def test_run_task_cli_fills_steps_from_journal(tmp_path):
    journal = Journal(tmp_path / "j.sqlite", Bus())
    journal.add(agent="demo", tool="noise", title="ignore", args={}, result={},
                colour="green", status="done")
    journal.add(agent="grok-loop", tool="demo_post_message", title="hi",
                args={"channel": "#team", "text": "hi"}, result={"ok": True},
                colour="green", status="done")
    # Pre-existing grok-loop row must not appear in steps (only ids after the run starts).
    before = journal.all()[-1]["id"]

    envelope = json.dumps({"result": "Posted."}).encode()

    class Proc:
        returncode = 0

        async def communicate(self):
            # Simulate the CLI hitting /mcp mid-run: a new journal row appears.
            journal.add(agent="grok-loop", tool="demo_create_event", title="Coffee",
                        args={"title": "Coffee"}, result={"event_id": "e1"},
                        colour="green", status="done")
            journal.add(agent="other", tool="skip_me", title="x", args={}, result={},
                        colour="green", status="done")
            return envelope, b""

        def kill(self):
            pass

    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "unused.sqlite"),
                   strgz_connector_token="tok", xai_api_key="")
    agent._CLI_TRUSTED = True  # skip inspect; this test covers journal steps + --tools/cwd
    with patch("strgz.agent.shutil.which", return_value="/usr/bin/grok"), \
            patch("strgz.agent.asyncio.create_subprocess_exec", new_callable=AsyncMock) as spawn:
        spawn.return_value = Proc()
        run = await agent.run_task_cli("do it", settings=cfg, journal=journal)

    assert run.reply == "Posted."
    assert [(s.tool, s.args, s.ok) for s in run.steps] == [
        ("demo_create_event", {"title": "Coffee"}, True),
    ]
    assert json.loads(run.steps[0].result) == {"event_id": "e1"}
    assert all(r["id"] > before or r["tool"] != "demo_create_event" for r in journal.all())

    args = list(spawn.await_args.args)
    assert "--tools" in args
    assert args[args.index("--tools") + 1] == "search_tool,use_tool"
    assert '""' not in args and "" not in args[args.index("--tools"):]
    cwd = Path(spawn.await_args.kwargs["cwd"]).resolve()
    assert cwd == (ROOT / ".scratch" / "grok-agent").resolve()
    config = (cwd / ".grok" / "config.toml").read_text()
    assert 'X-Agent = "grok-loop"' in config
    assert 'Authorization = "Bearer tok"' in config


async def test_run_task_cli_rejects_untrusted_workspace(tmp_path):
    agent._CLI_TRUSTED = None
    agent._CLI_WORKSPACE = None

    class InspectProc:
        returncode = 0

        async def communicate(self):
            return b"Project trusted: no\n", b""

        def kill(self):
            pass

    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "unused.sqlite"), xai_api_key="")
    with patch("strgz.agent.shutil.which", return_value="/usr/bin/grok"), \
            patch("strgz.agent.asyncio.create_subprocess_exec", new_callable=AsyncMock) as spawn:
        spawn.return_value = InspectProc()
        with pytest.raises(RuntimeError, match="Grok does not trust this repository yet"):
            await agent.run_task_cli("do it", settings=cfg, journal=Journal(tmp_path / "j.sqlite", Bus()))

    assert spawn.await_count == 1
    assert spawn.await_args.args[1] == "inspect"
    assert "-p" not in spawn.await_args.args


async def test_run_task_cli_proceeds_when_project_trusted(tmp_path):
    agent._CLI_TRUSTED = None
    agent._CLI_WORKSPACE = None
    envelope = json.dumps({"result": "ok"}).encode()
    calls: list[tuple] = []

    class Proc:
        def __init__(self, kind: str):
            self.kind = kind
            self.returncode = 0

        async def communicate(self):
            if self.kind == "inspect":
                return b"Project trusted: yes\n", b""
            return envelope, b""

        def kill(self):
            pass

    async def spawn(*args, **kwargs):
        kind = "inspect" if args[1:2] == ("inspect",) else "agent"
        calls.append((kind, args, kwargs))
        return Proc(kind)

    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "unused.sqlite"), xai_api_key="")
    with patch("strgz.agent.shutil.which", return_value="/usr/bin/grok"), \
            patch("strgz.agent.asyncio.create_subprocess_exec", side_effect=spawn):
        run = await agent.run_task_cli("do it", settings=cfg, journal=Journal(tmp_path / "j.sqlite", Bus()))

    assert run.reply == "ok"
    assert [c[0] for c in calls] == ["inspect", "agent"]
    agent_args = list(calls[1][1])
    assert agent_args[agent_args.index("--tools") + 1] == "search_tool,use_tool"
    assert agent._CLI_TRUSTED is True
