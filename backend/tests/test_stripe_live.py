"""The Stripe gate against real Stripe test mode. Runs only when STRIPE_SECRET_KEY in .env is a test key.

    cd backend && uv run pytest -q tests/test_stripe_live.py
"""

import pytest

from strgz.config import Settings
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import stripe_

pytestmark = pytest.mark.skipif(not stripe_.configured(), reason="needs STRIPE_SECRET_KEY=sk_test_... in .env")


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(stripe_, "_client_cache", None)  # its HTTP pool must not outlive this test's loop
    cfg = Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), strgz_hold_seconds=300,
                   strgz_demo=False)
    return build_world(cfg)


async def charge(w, amount_eur: float) -> str:
    token = current_agent.set("live-test")
    try:
        r = await w.mcp.call_tool("stripe_charge", {"amount_eur": amount_eur, "customer": "Strg+Z live test"})
    finally:
        current_agent.reset(token)
    return r.structured_content["payment_id"]


async def read(w, pid: str) -> dict:
    return await w.engine.call({"tool": "stripe_get_payment", "args": {"payment_id": pid}})


async def test_live_manual_capture_charge_cancel_reread_canceled(world):
    pid = await charge(world, 1.0)
    assert (await read(world, pid))["status"] == "requires_capture"

    [row] = await world.engine.rewind(0)

    assert (row["status"], row["verify"]["ok"]) == ("undone", True)
    assert await read(world, pid) == {"exists": True, "status": "canceled", "amount_eur": 1.0,
                                      "captured_eur": 0.0, "refunded_eur": 0.0}


async def test_live_captured_charge_refund_reread_refunded(world):
    pid = await charge(world, 1.5)
    released = await world.engine.release(world.journal.all()[0]["id"])
    assert (released["status"], released["colour"]) == ("done", "amber")

    [row] = await world.engine.rewind(0)

    assert (row["status"], row["verify"]["ok"]) == ("undone", True)
    assert (await read(world, pid))["refunded_eur"] == 1.5
