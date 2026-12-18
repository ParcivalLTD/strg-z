"""GET /api/board + board SSE: judges see the unknown tool's cards appear and vanish on rewind."""

import json

import pytest
from fastapi.testclient import TestClient

from strgz.config import Settings
from strgz.engine import current_agent
from strgz.infer import Inferrer
from strgz.server import create_app
from strgz.services import demo
from strgz.thirdparty import board
from tests.test_infer import sensible


def cfg_for(tmp_path, **kw) -> Settings:
    opts = {"strgz_demo": True, "strgz_board": True, "xai_api_key": "", **kw}
    return Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), **opts)


async def brain(messages: list[dict]) -> dict:
    return sensible(json.loads(messages[1]["content"]))


@pytest.fixture
def app(tmp_path):
    demo.reset()
    board.reset()
    board.on_change(None)
    application = create_app(cfg_for(tmp_path))
    application.state.world.engine.inferrer = Inferrer(brain, application.state.world.engine.call)
    return application


async def act(w, tool, **args):
    token = current_agent.set("grok-loop")
    try:
        return (await w.mcp.call_tool(tool, args)).structured_content
    finally:
        current_agent.reset(token)


async def test_board_endpoint_tracks_create_and_rewind(app):
    w = app.state.world
    with TestClient(app) as http:
        empty = http.get("/api/board").json()
        assert empty == {"columns": ["To do", "Doing", "Done"], "cards": []}

        card = await act(w, "board_create_card", title="Ship Strg+Z", column="To do")
        live = http.get("/api/board").json()
        assert live["cards"] == [
            {"card_id": card["card_id"], "title": "Ship Strg+Z", "column": "To do"}
        ]

        results = await w.engine.rewind(0)
        assert results and results[0]["status"] == "undone"
        assert http.get("/api/board").json()["cards"] == []


async def test_board_reset_clears_cards(app):
    w = app.state.world
    with TestClient(app) as http:
        await act(w, "board_create_card", title="Ship Strg+Z")
        assert http.get("/api/board").json()["cards"]
        http.post("/api/reset")
        assert http.get("/api/board").json()["cards"] == []


async def test_board_sse_publishes_on_mutation(app):
    w = app.state.world
    seen: list[dict] = []
    q = w.bus.subscribe()

    await act(w, "board_create_card", title="Visible", column="Doing")

    while not q.empty():
        ev, data = q.get_nowait()
        if ev == "board":
            seen.append(data)

    assert seen
    assert seen[-1]["cards"] == [
        {"card_id": seen[-1]["cards"][0]["card_id"], "title": "Visible", "column": "Doing"}
    ]
    w.bus.unsubscribe(q)


def test_board_off_returns_404(tmp_path):
    demo.reset()
    board.reset()
    board.on_change(None)
    app = create_app(cfg_for(tmp_path, strgz_board=False))
    with TestClient(app) as http:
        assert http.get("/api/board").status_code == 404
