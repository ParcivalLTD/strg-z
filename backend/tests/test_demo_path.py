"""The judge's path as a test: six task cards through the proxy, conflict, rewind — no network."""

import json

import pytest

from strgz.config import Settings
from strgz.engine import current_agent
from strgz.infer import Inferrer
from strgz.server import build_world
from strgz.services import demo
from strgz.thirdparty import board


def sensible(payload: dict) -> dict:
    """Answers the way a competent model does for board_* (card 6)."""
    call, args = payload["call"]["tool"], payload["call"]["args"]
    if "read_only_tools" in payload:
        if "card_id" in args:
            return {"read": {"tool": "board_get_card", "args": {"card_id": args["card_id"]}}, "why": "one card"}
        return {"read": {"tool": "board_list_cards", "args": {}}, "why": "the new card shows up in the list"}
    before = payload["state_before"]
    if call == "board_create_card":
        undo = {"tool": "board_delete_card", "args": {"card_id": payload["result"]["card_id"]}}
        return {"undo": undo, "label": "Delete card", "title": f"Board: add card “{args['title']}”"}
    if call == "board_move_card":
        undo = {"tool": "board_move_card", "args": {"card_id": args["card_id"], "column": before["column"]}}
        return {"undo": undo, "label": f"Move back to {before['column']}", "title": "Board: move card"}
    return {"undo": None, "title": call, "why": "no idea"}


class Brain:
    async def __call__(self, messages: list[dict]) -> dict:
        return sensible(json.loads(messages[1]["content"]))


@pytest.fixture
def world(tmp_path):
    demo.reset()
    board.reset()
    cfg = Settings(
        _env_file=None,
        strgz_db=str(tmp_path / "j.sqlite"),
        strgz_hold_seconds=3600,  # don't auto-release held emails during the test
        strgz_demo=True,
        strgz_board=True,
        xai_api_key="",
    )
    w = build_world(cfg)
    w.engine.inferrer = Inferrer(Brain(), w.engine.call)
    return w


async def act(w, tool: str, **args):
    token = current_agent.set("grok-loop")
    try:
        return (await w.mcp.call_tool(tool, args)).structured_content
    finally:
        current_agent.reset(token)


async def play_six_cards(world):
    """Drive the tool calls the six task cards in docs/task-cards.md would make."""
    # 1. Coffee with Anna
    coffee = await act(
        world,
        "demo_create_event",
        title="Coffee with Anna",
        when="tomorrow 09:00",
        guests=["anna@example.com"],
    )
    # 2. Stand-up post
    await act(
        world,
        "demo_post_message",
        channel="#team",
        text="Stand-up: shipped the undo proxy, demo at 14:00.",
    )
    # 3. Workshop invoice
    await act(world, "demo_charge", amount_eur=20.0, customer="Muster GmbH")
    # 4. Team offsite (multi-step)
    await act(world, "demo_create_event", title="Team offsite", when="next Friday 10:00")
    await act(
        world,
        "demo_post_message",
        channel="#team",
        text="the offsite is booked for next Friday at 10:00",
    )
    await act(world, "demo_charge", amount_eur=150.0, customer="Muster GmbH")
    await act(
        world,
        "demo_send_email",
        to="anna@example.com",
        subject="Team offsite plan",
        body="See you next Friday at 10:00.",
    )
    # 5. Broken heating — held, then released on stage (honest red)
    await act(
        world,
        "demo_send_email",
        to="landlord@example.com",
        subject="Broken heating",
        body="The heating in my flat is broken; when can someone come?",
    )
    heating_id = next(
        r["id"]
        for r in world.journal.all()
        if r["tool"] == "demo_send_email" and r["result"]["to"] == "landlord@example.com"
    )
    await world.engine.release(heating_id)
    # 6. Project board (inferred undo)
    card = await act(world, "board_create_card", title="Ship Strg+Z", column="To do")
    await act(world, "board_move_card", card_id=card["card_id"], column="Doing")
    return coffee


async def test_demo_path_conflict_then_clean_rewind(world):
    coffee = await play_six_cards(world)
    assert len(world.journal.all()) >= 10

    # Judge edits the coffee event by hand → conflict check on rewind.
    demo.person_edits_event(coffee["id"], "Coffee with Anna (moved to 10:00)")

    await world.engine.rewind(0)
    by_id = {r["id"]: r for r in world.journal.all()}
    coffee_row = next(r for r in by_id.values() if r["result"] and r["result"].get("id") == coffee["id"])
    assert coffee_row["status"] == "conflict"
    assert coffee["id"] in demo.WORLD["events"]

    await world.engine.resolve_conflict(coffee_row["id"], "overwrite")

    # Demo world empty of live objects; payments left canceled; sent mail kept + correction.
    assert demo.WORLD["events"] == {}
    assert demo.WORLD["messages"] == {}
    assert demo.WORLD["drafts"] == {}
    assert board.CARDS == {}
    assert all(p["status"] == "canceled" for p in demo.WORLD["payments"].values())
    assert any(m["subject"].startswith("Correction") for m in demo.WORLD["sent"].values())

    final = world.journal.all()
    statuses = {r["status"] for r in final}
    assert "failed" not in statuses
    assert statuses <= {"undone", "compensated"}

    heating = next(
        r for r in final if r["tool"] == "demo_send_email" and r["args"].get("to") == "landlord@example.com"
    )
    assert heating["status"] == "compensated"
    assert heating["colour"] == "red"
