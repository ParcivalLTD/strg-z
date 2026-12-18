"""Undo inference for a tool nobody wrote an undo for: Grok proposes, the re-read decides."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from strgz.config import ROOT, Settings
from strgz.engine import current_agent
from strgz.infer import INFERRED_NOTE, Inferrer, grok_cli_brain
from strgz.server import build_world
from strgz.services import demo
from strgz.thirdparty import board


def sensible(payload: dict) -> dict:
    """Answers the way a competent model does."""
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
    def __init__(self, answer=sensible):
        self.answer, self.seen = answer, []

    async def __call__(self, messages: list[dict]) -> dict:
        payload = json.loads(messages[1]["content"])
        self.seen.append(payload)
        return self.answer(payload)


@pytest.fixture
def world(tmp_path):
    demo.reset()
    board.reset()
    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), strgz_demo=True, strgz_board=True,
                   xai_api_key="")
    return build_world(cfg)


def grok(world, answer=sensible) -> Brain:
    brain = Brain(answer)
    world.engine.inferrer = Inferrer(brain, world.engine.call)
    return brain


async def act(w, tool, **args):
    token = current_agent.set("grok-loop")
    try:
        return (await w.mcp.call_tool(tool, args)).structured_content
    finally:
        current_agent.reset(token)


async def test_inferred_undo_is_verified_by_re_read(world):
    grok(world)
    card = await act(world, "board_create_card", title="Ship Strg+Z")
    await act(world, "board_move_card", card_id=card["card_id"], column="Doing")

    rows = world.journal.all()
    assert [(r["service"], r["colour"], r["note"]) for r in rows] == [("unknown", "green", INFERRED_NOTE)] * 2
    assert rows[0]["undo"]["tool"] == "board_delete_card" and rows[0]["expect"] == {"cards": []}
    assert rows[1]["undo"]["args"] == {"card_id": card["card_id"], "column": "To do"}

    results = await world.engine.rewind(0)

    assert [(r["tool"], r["status"], r["verify"]["ok"]) for r in results] == [
        ("board_move_card", "undone", True), ("board_create_card", "undone", True)]
    assert board.CARDS == {}


async def test_read_only_tools_pass_through_unlogged(world):
    brain = grok(world)
    card = await act(world, "board_create_card", title="x")
    calls = len(brain.seen)
    await act(world, "board_list_cards")
    await act(world, "board_get_card", card_id=card["card_id"])
    assert len(world.journal.all()) == 1 and len(brain.seen) == calls


async def test_wrong_guess_fails_red_never_undone(world):
    def wrong(p):
        a = sensible(p)
        if "undo_tools" in p and p["call"]["tool"] == "board_move_card":
            a["undo"]["args"]["column"] = "Done"
        return a

    grok(world, wrong)
    card = await act(world, "board_create_card", title="x")
    first = world.journal.all()[0]["id"]
    await act(world, "board_move_card", card_id=card["card_id"], column="Doing")

    [row] = await world.engine.rewind(first)

    assert row["status"] == "failed" and row["verify"]["ok"] is False
    assert "Done" in row["verify"]["diff"]


async def test_read_that_does_not_show_the_change_is_red(world):
    def blind(p):
        if "read_only_tools" in p:
            return {"read": {"tool": "board_list_cards", "args": {"column": "Done"}}}
        return sensible(p)

    grok(world, blind)
    await act(world, "board_create_card", title="x")
    row = world.journal.all()[0]
    assert (row["colour"], row["undo"]) == ("red", None)
    assert "doesn't show this change" in row["note"]


async def test_model_may_only_pick_declared_read_only_tools(world):
    def sneaky(p):
        if "read_only_tools" in p:
            return {"read": {"tool": "board_delete_card", "args": {"card_id": "card_1"}}}
        return sensible(p)

    grok(world, sneaky)
    card = await act(world, "board_create_card", title="x")
    row = world.journal.all()[0]
    assert row["colour"] == "red" and "not one of" in row["note"]
    assert card["card_id"] in board.CARDS  # the agent's call still happened


async def test_model_failure_never_blocks_the_call(world):
    def broken(p):
        raise RuntimeError("model timeout")

    grok(world, broken)
    card = await act(world, "board_create_card", title="x")
    row = world.journal.all()[0]
    assert card["card_id"] in board.CARDS
    assert (row["colour"], row["undo"]) == ("red", None) and "model timeout" in row["note"]


async def test_person_edit_after_inferred_action_is_a_conflict(world):
    grok(world)
    card = await act(world, "board_create_card", title="Ship it")
    board.CARDS[card["card_id"]]["title"] = "Ship it (edited by Anna)"

    [row] = await world.engine.rewind(0)

    assert row["status"] == "conflict"
    assert card["card_id"] in board.CARDS


async def test_without_grok_unknown_tools_stay_honest_red(world):
    await act(world, "board_create_card", title="x")
    row = world.journal.all()[0]
    assert (row["service"], row["colour"], row["undo"]) == ("unknown", "red", None)


async def test_grok_cli_brain_runs_outside_the_repository(tmp_path):
    """Inference must not inherit the repo cwd (skills / .grok config steal the single turn)."""
    answer = {"read": {"tool": "board_list_cards", "args": {}}, "why": "list"}
    envelope = json.dumps({"result": json.dumps(answer)}).encode()

    class Proc:
        returncode = 0

        async def communicate(self):
            return envelope, b""

        def kill(self):
            pass

    with patch("strgz.infer.shutil.which", return_value="/usr/bin/grok"), \
            patch("strgz.infer.asyncio.create_subprocess_exec", new_callable=AsyncMock) as spawn:
        spawn.return_value = Proc()
        brain = grok_cli_brain(binary="/usr/bin/grok")
        out = await brain([{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"}])

    assert out == answer
    assert spawn.await_count == 1
    cwd = Path(spawn.await_args.kwargs["cwd"]).resolve()
    repo = ROOT.resolve()
    assert cwd != repo and repo not in cwd.parents
    assert "--max-turns" in spawn.await_args.args
    assert spawn.await_args.args[spawn.await_args.args.index("--max-turns") + 1] == "1"
