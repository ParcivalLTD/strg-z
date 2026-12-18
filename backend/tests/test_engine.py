"""The guarantees the demo stands on, exercised through the real MCP path on the demo service."""

import asyncio

import pytest

from strgz.config import Settings
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import demo


@pytest.fixture
def world(tmp_path):
    demo.reset()
    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), strgz_hold_seconds=30,
                   strgz_confirm_timeout=1, strgz_demo=True)
    return build_world(cfg)


async def act(w, tool, **args):
    token = current_agent.set("test")
    try:
        return (await w.mcp.call_tool(f"demo_{tool}", args)).structured_content
    finally:
        current_agent.reset(token)


def statuses(w):
    return [(r["tool"], r["status"]) for r in w.journal.all()]


async def test_rewind_undoes_newest_first_and_verifies(world):
    await act(world, "create_event", title="Coffee", when="9:00")
    await act(world, "post_message", channel="#team", text="hi")
    await act(world, "charge", amount_eur=20.0, customer="c")
    assert [s for _, s in statuses(world)] == ["done", "done", "done"]

    results = await world.engine.rewind(0)

    assert [r["tool"] for r in results] == ["demo_charge", "demo_post_message", "demo_create_event"]
    assert all(r["status"] == "undone" and r["verify"]["ok"] for r in results)
    assert demo.WORLD["events"] == {} and demo.WORLD["messages"] == {}
    assert next(iter(demo.WORLD["payments"].values()))["status"] == "canceled"


async def test_rewind_to_id_keeps_older_actions(world):
    await act(world, "post_message", channel="#a", text="keep me")
    first = world.journal.all()[0]["id"]
    await act(world, "post_message", channel="#a", text="undo me")

    await world.engine.rewind(first)

    assert [s for _, s in statuses(world)] == ["done", "undone"]
    assert [m["text"] for m in demo.WORLD["messages"].values()] == ["keep me"]


async def test_person_edit_triggers_conflict_instead_of_overwrite(world):
    ev = await act(world, "create_event", title="Coffee", when="9:00")
    demo.person_edits_event(ev["id"], "Coffee at 10")

    [row] = await world.engine.rewind(0)

    assert row["status"] == "conflict"
    assert "Coffee at 10" in row["verify"]["diff"]
    assert ev["id"] in demo.WORLD["events"]  # the person's change survived

    resolved = await world.engine.resolve_conflict(row["id"], "overwrite")
    assert resolved["status"] == "undone"
    assert ev["id"] not in demo.WORLD["events"]


async def test_keep_leaves_the_persons_change(world):
    ev = await act(world, "create_event", title="Coffee", when="9:00")
    demo.person_edits_event(ev["id"], "Coffee at 10")
    [row] = await world.engine.rewind(0)

    kept = await world.engine.resolve_conflict(row["id"], "keep")

    assert kept["status"] == "done"
    assert demo.WORLD["events"][ev["id"]]["title"] == "Coffee at 10"


async def test_unverified_undo_is_failed_never_undone(world, monkeypatch):
    await act(world, "post_message", channel="#a", text="sticky")
    class Sticky(dict):  # delete silently does nothing
        def pop(self, *a, **k):
            return None

    monkeypatch.setitem(demo.WORLD, "messages", Sticky(demo.WORLD["messages"]))

    [row] = await world.engine.rewind(0)

    assert row["status"] == "failed"
    assert row["verify"]["ok"] is False


async def test_held_email_is_green_until_release_then_compensated(world):
    await act(world, "send_email", to="x@y", subject="Heating", body="...")
    row = world.journal.all()[0]
    assert (row["status"], row["colour"]) == ("held", "green")
    assert len(demo.WORLD["drafts"]) == 1 and demo.WORLD["sent"] == {}

    [undone] = await world.engine.rewind(0)
    assert undone["status"] == "undone"
    assert demo.WORLD["drafts"] == {} and demo.WORLD["sent"] == {}


async def test_released_email_turns_red_and_rewind_sends_correction(world):
    await act(world, "send_email", to="x@y", subject="Heating", body="...")
    row_id = world.journal.all()[0]["id"]

    released = await world.engine.release(row_id)
    assert (released["status"], released["colour"]) == ("done", "red")
    assert len(demo.WORLD["sent"]) == 1

    [row] = await world.engine.rewind(0)
    assert row["status"] == "compensated"
    assert any(m["subject"].startswith("Correction") for m in demo.WORLD["sent"].values())


async def test_hold_releases_by_itself(world):
    world.engine.hold_seconds = 0.05
    await act(world, "send_email", to="x@y", subject="Heating", body="...")
    await asyncio.sleep(0.2)
    assert world.journal.all()[0]["status"] == "done"
    assert len(demo.WORLD["sent"]) == 1


async def test_rename_undo_restores_the_snapshot(world):
    ev = await act(world, "create_event", title="Coffee", when="9:00")
    created = world.journal.all()[0]["id"]
    await act(world, "rename_event", event_id=ev["id"], title="Tea")

    await world.engine.rewind(created)

    assert demo.WORLD["events"][ev["id"]]["title"] == "Coffee"
    assert statuses(world)[-1] == ("demo_rename_event", "undone")


async def test_unknown_tool_is_logged_red_without_undo(world):
    await act(world, "delete_message", ts="nope")  # an undo-side tool called directly by an agent
    row = world.journal.all()[0]
    assert (row["colour"], row["service"], row["undo"]) == ("red", "unknown", None)
