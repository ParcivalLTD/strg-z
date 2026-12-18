"""Voice token JWT + voice tool helpers against the FastAPI app."""

from __future__ import annotations

import json

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from strgz.config import Settings
from strgz.server import VOICE_ROOM, create_app
from strgz.services import demo
from voice import tools


def cfg_for(tmp_path, **kw) -> Settings:
    base = {
        "_env_file": None,
        "strgz_db": str(tmp_path / "j.sqlite"),
        "strgz_demo": True,
        "strgz_board": False,
        "strgz_hold_seconds": 30,
        "xai_api_key": "",
        "livekit_url": "ws://localhost:7880",
        "livekit_api_key": "devkey",
        "livekit_api_secret": "secret",
    }
    base.update(kw)
    return Settings(**base)


@pytest.fixture
def app(tmp_path):
    demo.reset()
    return create_app(cfg_for(tmp_path))


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def test_voice_token_returns_jwt_for_strgz_demo(client):
    r = client.post("/api/voice/token")
    assert r.status_code == 200
    body = r.json()
    assert body["url"] == "ws://localhost:7880"
    assert body["room"] == VOICE_ROOM == "strgz-demo"
    claims = jwt.decode(body["token"], "secret", algorithms=["HS256"])
    assert claims["iss"] == "devkey"
    assert claims["video"]["room"] == "strgz-demo"
    assert claims["video"]["roomJoin"] is True
    assert claims["sub"].startswith("web-")


def test_voice_token_503_without_livekit(tmp_path):
    app = create_app(cfg_for(tmp_path, livekit_url="", livekit_api_key="", livekit_api_secret=""))
    with TestClient(app) as c:
        r = c.post("/api/voice/token")
    assert r.status_code == 503


async def test_list_recent_and_rewind_via_asgi(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        empty = await tools.list_recent(client=http)
        assert "Nothing" in empty

        # Seed a couple of demo actions through the real MCP mount.
        for kind in ("event", "post"):
            r = await http.post("/api/demo/act", json={"kind": kind})
            assert r.status_code == 200

        summary = await tools.list_recent(limit=6, client=http)
        assert "#1" in summary and "#2" in summary
        assert "green" in summary or "amber" in summary or "red" in summary

        spoken = await tools.rewind(to_id=0, client=http)
        assert "Rewound" in spoken or "Nothing to undo" in spoken


async def test_confirm_action_and_resolve_conflict_http_shapes():
    """Tool helpers speak the right summary for confirm / conflict responses."""

    async def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/confirm/9":
            return httpx.Response(200, json={"id": 9, "status": "blocked"})
        if path == "/api/conflict/4":
            body = json.loads(request.content)
            assert body["choice"] == "keep"
            return httpx.Response(200, json={"id": 4, "status": "undone"})
        return httpx.Response(404, text="no")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        blocked = await tools.confirm_action(9, False, client=http)
        assert "blocked" in blocked and "#9" in blocked
        kept = await tools.resolve_conflict(4, "keep", client=http)
        assert "keep" in kept and "#4" in kept
        bad = await tools.resolve_conflict(4, "maybe", client=http)
        assert "keep" in bad and "overwrite" in bad


async def test_alert_for_action_and_sse_parse():
    assert tools.alert_for_action({"id": 3, "status": "done", "title": "x"}) is None
    pending = tools.alert_for_action({"id": 3, "status": "pending", "title": "send email"})
    assert pending and "cannot be taken back" in pending
    conflict = tools.alert_for_action({"id": 4, "status": "conflict", "title": "Coffee"})
    assert conflict and "keep" in conflict.lower()

    buf = 'event: action\ndata: {"id": 1, "status": "pending"}\n\n' "event: hello\ndata: {\"now\": \"t\"}\n\npartial"
    events, rest = tools.parse_sse_chunk(buf)
    assert events[0][0] == "action" and events[0][1]["id"] == 1
    assert events[1][0] == "hello"
    assert rest == "partial"
