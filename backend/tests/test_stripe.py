"""Stripe wrapper through the real MCP path, against an in-memory Stripe API (tests/stripe_fake.py)."""

import asyncio

import pytest
from fastmcp.exceptions import ToolError
from stripe_fake import FakeStripe

from strgz.config import Settings, settings
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import stripe_


@pytest.fixture
def fake(monkeypatch):
    f = FakeStripe()
    client = f.client()
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_fake")
    monkeypatch.setattr(settings, "stripe_customer_id", "")
    monkeypatch.setattr(settings, "stripe_payment_method", "pm_card_visa")
    monkeypatch.setattr(stripe_, "_client", lambda: client)
    return f


@pytest.fixture
def world(tmp_path, fake):
    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), strgz_hold_seconds=30,
                   strgz_confirm_timeout=1, strgz_demo=False)
    w = build_world(cfg)
    assert "stripe" in w.mounted
    return w


async def act(w, tool, **args):
    token = current_agent.set("test")
    try:
        return (await w.mcp.call_tool(f"stripe_{tool}", args)).structured_content
    finally:
        current_agent.reset(token)


async def read(w, pid):
    return await w.engine.call({"tool": "stripe_get_payment", "args": {"payment_id": pid}})


async def test_gate_authorise_then_rewind_cancels_and_rereads_canceled(world, fake):
    p = await act(world, "charge", amount_eur=49.0, customer="Lukas Becker")
    row = world.journal.all()[0]
    assert (row["status"], row["colour"], row["title"]) == ("held", "green", "Charge Lukas Becker €49.00")
    assert row["hold_until"] is not None
    assert fake.intents[p["payment_id"]]["status"] == "requires_capture"
    assert fake.intents[p["payment_id"]]["amount_received"] == 0

    [undone] = await world.engine.rewind(0)

    assert (undone["status"], undone["colour"], undone["verify"]) == ("undone", "green", {"ok": True, "diff": None})
    assert await read(world, p["payment_id"]) == {"exists": True, "status": "canceled", "amount_eur": 49.0,
                                                  "captured_eur": 0.0, "refunded_eur": 0.0}
    assert world.engine.holds == {}


async def test_released_charge_is_captured_amber_and_rewind_refunds(world, fake):
    p = await act(world, "charge", amount_eur=12.34, customer="Studio Wendt")
    row_id = world.journal.all()[0]["id"]

    released = await world.engine.release(row_id)
    assert (released["status"], released["colour"]) == ("done", "amber")
    assert released["undo"] == {"tool": "stripe_refund_payment", "label": "Refund €12.34"}
    assert fake.intents[p["payment_id"]]["amount_received"] == 1234

    [row] = await world.engine.rewind(0)

    assert (row["status"], row["colour"], row["verify"]["ok"]) == ("undone", "amber", True)
    assert await read(world, p["payment_id"]) == {"exists": True, "status": "succeeded", "amount_eur": 12.34,
                                                  "captured_eur": 12.34, "refunded_eur": 12.34}


async def test_hold_captures_by_itself(world, fake):
    world.engine.hold_seconds = 0.05
    p = await act(world, "charge", amount_eur=5.0, customer="c")
    await asyncio.sleep(0.3)
    assert (world.journal.all()[0]["status"], world.journal.all()[0]["colour"]) == ("done", "amber")
    assert fake.intents[p["payment_id"]]["status"] == "succeeded"


async def test_rewind_newest_first_keeps_older_payment(world, fake):
    keep = await act(world, "charge", amount_eur=1.0, customer="keep")
    first = world.journal.all()[0]["id"]
    drop = await act(world, "charge", amount_eur=2.0, customer="drop")

    await world.engine.rewind(first)

    assert fake.intents[keep["payment_id"]]["status"] == "requires_capture"
    assert fake.intents[drop["payment_id"]]["status"] == "canceled"
    assert [r["status"] for r in world.journal.all()] == ["held", "undone"]


async def test_capture_in_dashboard_is_a_conflict_not_a_silent_cancel(world, fake):
    p = await act(world, "charge", amount_eur=20.0, customer="Muster GmbH")
    fake.capture_by_hand(p["payment_id"])

    [row] = await world.engine.rewind(0)

    assert row["status"] == "conflict"
    assert "status: 'requires_capture' → 'succeeded'" in row["verify"]["diff"]
    assert fake.intents[p["payment_id"]]["status"] == "succeeded"

    forced = await world.engine.resolve_conflict(row["id"], "overwrite")
    assert forced["status"] == "failed"  # a captured payment can't be cancelled; never shown as undone
    assert "cannot cancel" in forced["verify"]["diff"]


async def test_declined_card_is_an_error_and_logs_nothing(world, fake, monkeypatch):
    monkeypatch.setattr(settings, "stripe_payment_method", "pm_card_chargeDeclined")
    with pytest.raises(ToolError, match="declined"):
        await act(world, "charge", amount_eur=20.0, customer="c")
    assert world.journal.all() == [] and fake.intents == {}


async def test_card_needing_3ds_is_cancelled_not_left_half_done(world, fake, monkeypatch):
    monkeypatch.setattr(settings, "stripe_payment_method", "pm_card_authenticationRequired")
    with pytest.raises(ToolError, match="not authorised"):
        await act(world, "charge", amount_eur=20.0, customer="c")
    assert [pi["status"] for pi in fake.intents.values()] == ["canceled"]
    assert world.journal.all() == []


async def test_amount_below_stripe_minimum_is_refused(world, fake):
    with pytest.raises(ToolError, match="0.50"):
        await act(world, "charge", amount_eur=0.2, customer="c")
    assert fake.intents == {}


async def test_unknown_payment_reads_absent(world):
    assert await read(world, "pi_nope") == {"exists": False}


async def test_agent_calling_refund_directly_is_honest_red(world, fake):
    p = await act(world, "charge", amount_eur=3.0, customer="c")
    await world.engine.release(world.journal.all()[0]["id"])
    await act(world, "refund_payment", payment_id=p["payment_id"])
    row = world.journal.all()[-1]
    assert (row["colour"], row["service"], row["undo"]) == ("red", "unknown", None)


def test_live_keys_are_never_mounted(monkeypatch):
    for key, ok in [("sk_test_x", True), ("rk_test_x", True), ("sk_live_x", False), ("rk_live_x", False),
                    ("", False)]:
        monkeypatch.setattr(settings, "stripe_secret_key", key)
        assert stripe_.configured() is ok
