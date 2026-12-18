"""All six task cards against real Grok, then one rewind of everything. Skipped without XAI_API_KEY.

    uv run pytest -q tests/test_live_grok.py -s
"""

from collections import Counter

import pytest
from fastmcp import Client

from strgz import agent
from strgz.config import Settings
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import demo
from strgz.thirdparty import board

KEY = Settings().xai_api_key
pytestmark = pytest.mark.skipif(not KEY, reason="XAI_API_KEY not set")


async def test_all_six_cards_land_on_the_timeline_and_rewind_clean(tmp_path):
    demo.reset()
    board.reset()
    cfg = Settings(strgz_db=str(tmp_path / "j.sqlite"), strgz_demo=True, strgz_board=True, strgz_hold_seconds=600)
    w = build_world(cfg)
    assert w.engine.inferrer is not None

    per_card: dict[int, list[dict]] = {}
    token = current_agent.set(agent.AGENT)
    try:
        async with Client(w.mcp) as client:
            for c in agent.load_cards():
                seen = len(w.journal.all())
                run = await agent.run_task(c.prompt, client, w.llm, w.model)
                per_card[c.n] = w.journal.all()[seen:]
                print(f"card {c.n}: {[s.tool for s in run.steps]} → {run.reply}")
    finally:
        current_agent.reset(token)

    assert all(per_card[n] for n in range(1, 7)), {n: len(r) for n, r in per_card.items()}
    assert all(r["agent"] == "grok-loop" for rows in per_card.values() for r in rows)
    assert len(Counter(r["tool"] for r in per_card[4])) >= 4  # multi-step: four different actions
    assert per_card[1][0]["colour"] == "amber"  # guest invited
    assert any(r["status"] == "held" for r in per_card[5])
    inferred = per_card[6]
    assert inferred and all(r["service"] == "unknown" and r["undo"] for r in inferred), inferred

    results = await w.engine.rewind(0)

    bad = [(r["tool"], r["status"], r["verify"]) for r in results if r["status"] != "undone"]
    assert not bad, bad
    assert board.CARDS == {} or all(c["archived"] for c in board.CARDS.values())
