"""The agent fixes its own mistake: it lists what it did and undoes its own actions through the proxy.

Wrong client (card 7): Grok did card 4 for Acme, is told it was Apex, and takes back only its Acme actions,
with the same conflict check and re-read as the slider. It can never touch a person's or another agent's rows.
"""

import json

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from test_agent import ScriptedGrok

from strgz import agent
from strgz.config import Settings
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import demo
from strgz.thirdparty import board

ACME = [
    ("demo_create_event", {"title": "Acme Launch Kickoff", "when": "next Monday 9:00"}),
    ("demo_post_message", {"channel": "#team", "text": "Acme GmbH goes live Monday at 9:00"}),
    ("demo_charge", {"amount_eur": 250.0, "customer": "Muster GmbH"}),
]


@pytest.fixture
def world(tmp_path):
    demo.reset()
    board.reset()
    return build_world(Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), strgz_demo=True,
                                strgz_board=True, strgz_hold_seconds=30, xai_api_key=""))


async def call_as(world, who: str, tool: str, args: dict):
    token = current_agent.set(who)
    try:
        async with Client(world.mcp) as client:
            return await client.call_tool(tool, args)
    finally:
        current_agent.reset(token)


async def do_acme(world) -> list[int]:
    for tool, args in ACME:
        await call_as(world, agent.AGENT, tool, args)
    return [r["id"] for r in world.journal.all()]


def test_card_7_is_the_wrong_client_fix():
    c = agent.card(7)
    assert "Apex" in c.prompt and "Acme" in c.prompt


async def test_my_actions_lists_only_my_rows_newest_first_and_is_not_logged(world):
    ids = await do_acme(world)
    await call_as(world, "voice", "demo_post_message", {"channel": "#team", "text": "not grok"})

    r = await call_as(world, agent.AGENT, "strgz_my_actions", {})
    listed = r.structured_content["actions"]
    assert [a["id"] for a in listed] == list(reversed(ids))
    assert all(a["can_undo"] for a in listed)
    assert len(world.journal.all()) == 4  # listing isn't an action, and the voice post is still there


async def test_agent_undoes_its_own_action_verified(world):
    ids = await do_acme(world)
    r = await call_as(world, agent.AGENT, "strgz_undo", {"action_id": ids[1]})

    assert r.structured_content["status"] == "undone"
    assert "verified" in r.structured_content["message"]
    assert demo.snapshot()["messages"] == []
    rows = {row["id"]: row for row in world.journal.all()}
    assert rows[ids[1]]["note"].startswith("grok-loop caught its own mistake")
    assert rows[ids[0]]["status"] == rows[ids[2]]["status"] == "done"  # only what it asked for
    assert len(rows) == 3  # the undo itself isn't logged as a new action

    again = await call_as(world, agent.AGENT, "strgz_undo", {"action_id": ids[1]})
    assert "already undone" in again.structured_content["message"]


async def test_agent_cannot_undo_someone_elses_action(world):
    await call_as(world, "voice", "demo_post_message", {"channel": "#team", "text": "theirs"})
    theirs = world.journal.all()[0]["id"]
    with pytest.raises(ToolError, match="not done by you"):
        await call_as(world, agent.AGENT, "strgz_undo", {"action_id": theirs})
    with pytest.raises(ToolError, match="no action"):
        await call_as(world, agent.AGENT, "strgz_undo", {"action_id": 999})
    assert world.journal.get(theirs)["status"] == "done"
    assert len(demo.snapshot()["messages"]) == 1


async def test_a_persons_edit_stops_the_agents_undo(world):
    ids = await do_acme(world)
    event_id = world.journal.get(ids[0])["result"]["id"]
    demo.person_edits_event(event_id, "Kickoff (moved by Anna)")

    r = await call_as(world, agent.AGENT, "strgz_undo", {"action_id": ids[0]})
    assert r.structured_content["status"] == "conflict"
    assert "someone changed this" in r.structured_content["message"]
    assert demo.snapshot()["events"][0]["title"] == "Kickoff (moved by Anna)"


async def test_wrong_client_card_end_to_end(world):
    """Card 4 for Acme, then card 7: Grok looks up its actions, undoes them, and redoes them for Apex."""
    ids = await do_acme(world)
    apex = [(t, json.loads(json.dumps(a).replace("Acme", "Apex"))) for t, a in ACME]
    llm = ScriptedGrok(
        [("strgz_my_actions", {})],
        [("strgz_undo", {"action_id": i}) for i in reversed(ids)],
        apex,
        "Took back the three Acme actions and redid them for Apex.",
    )
    token = current_agent.set(agent.AGENT)
    try:
        async with Client(world.mcp) as client:
            run = await agent.run_task(agent.card(7).prompt, client, llm, "grok-test")
    finally:
        current_agent.reset(token)

    assert all(s.ok for s in run.steps)
    tool_names = {t["function"]["name"] for t in llm.requests[0]["tools"]}
    assert {"strgz_my_actions", "strgz_undo"} <= tool_names
    assert "strgz_undo" in llm.requests[0]["messages"][0]["content"]  # the system prompt says how

    rows = world.journal.all()
    assert [r["status"] for r in rows[:3]] == ["undone"] * 3
    assert [r["status"] for r in rows[3:]] == ["done"] * 3
    world_now = demo.snapshot()
    assert [e["title"] for e in world_now["events"]] == ["Apex Launch Kickoff"]
    assert [m["text"] for m in world_now["messages"]] == ["Apex GmbH goes live Monday at 9:00"]
