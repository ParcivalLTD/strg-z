"""Verification gate for brief F: GET /api/demo/world tracks act + reset, edit-event + world SSE."""

import pytest
from fastapi.testclient import TestClient

from strgz.config import Settings
from strgz.server import create_app
from strgz.services import demo


def cfg_for(tmp_path, **kw) -> Settings:
    opts = {"strgz_demo": True, "strgz_board": True, "xai_api_key": "", "mailpit_api_url": "", **kw}
    return Settings(_env_file=None, strgz_db=str(tmp_path / "j.sqlite"), **opts)


@pytest.fixture
def app(tmp_path):
    demo.on_change(None)
    demo.reset()
    return create_app(cfg_for(tmp_path))


def test_world_tracks_demo_act_and_clears_on_reset(app):
    with TestClient(app) as http:
        empty = http.get("/api/demo/world").json()
        assert empty["events"] == []
        assert empty["messages"] == []
        assert empty["payments"] == []
        assert empty["drafts"] == []
        assert empty["sent"] == []

        assert http.post("/api/demo/act", json={"kind": "event"}).status_code == 200
        assert http.post("/api/demo/act", json={"kind": "post"}).status_code == 200
        assert http.post("/api/demo/act", json={"kind": "payment"}).status_code == 200
        assert http.post("/api/demo/act", json={"kind": "email"}).status_code == 200

        live = http.get("/api/demo/world").json()
        assert len(live["events"]) == 1
        assert live["events"][0]["title"] == "Coffee with Anna"
        assert live["events"][0]["guests"] == ["anna@example.com"]
        assert len(live["messages"]) == 1
        assert live["messages"][0]["channel"] == "#team"
        assert len(live["payments"]) == 1
        assert live["payments"][0]["status"] == "requires_capture"
        assert len(live["drafts"]) == 1
        assert live["drafts"][0]["subject"] == "Heating is broken"
        assert live["drafts"][0].get("hold_until")  # journal hold stamped onto the draft
        assert live["sent"] == []
        assert live["mailpit"] is None

        assert http.post("/api/reset").status_code == 200
        cleared = http.get("/api/demo/world").json()
        assert cleared["events"] == []
        assert cleared["messages"] == []
        assert cleared["payments"] == []
        assert cleared["drafts"] == []
        assert cleared["sent"] == []


def test_edit_event_updates_world_and_publishes_sse(app):
    w = app.state.world
    with TestClient(app) as http:
        http.post("/api/demo/act", json={"kind": "event"})
        ev = http.get("/api/demo/world").json()["events"][0]
        event_id = ev["id"]

        q = w.bus.subscribe()
        while not q.empty():
            q.get_nowait()

        r = http.post(f"/api/demo/edit-event/{event_id}", json={"title": "Coffee with Anna (moved to 10:00)"})
        assert r.status_code == 200
        assert r.json()["title"] == "Coffee with Anna (moved to 10:00)"

        world = http.get("/api/demo/world").json()
        assert world["events"][0]["title"] == "Coffee with Anna (moved to 10:00)"

        seen = []
        while not q.empty():
            ev_name, data = q.get_nowait()
            if ev_name == "world":
                seen.append(data)
        assert seen
        assert seen[-1]["events"][0]["title"] == "Coffee with Anna (moved to 10:00)"
        w.bus.unsubscribe(q)


def test_world_sse_publishes_on_demo_act(app):
    w = app.state.world
    q = w.bus.subscribe()
    with TestClient(app) as http:
        http.post("/api/demo/act", json={"kind": "post"})

    seen = []
    while not q.empty():
        ev_name, data = q.get_nowait()
        if ev_name == "world":
            seen.append(data)
    assert seen
    assert len(seen[-1]["messages"]) == 1
    assert seen[-1]["messages"][0]["text"].startswith("Stand-up")
    w.bus.unsubscribe(q)


def test_world_off_returns_404(tmp_path):
    demo.on_change(None)
    demo.reset()
    app = create_app(cfg_for(tmp_path, strgz_demo=False))
    with TestClient(app) as http:
        assert http.get("/api/demo/world").status_code == 404
        assert http.post("/api/demo/edit-event/ev_1", json={"title": "x"}).status_code == 404
