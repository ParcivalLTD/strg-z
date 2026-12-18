"""FastAPI app: REST + SSE for the UI, and the MCP endpoint (/mcp) every agent talks to.

Run:  uv run uvicorn --factory strgz.server:create_app --port 8000 --reload
"""

import asyncio
import importlib
import itertools
import json
import urllib.error
import urllib.request
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastmcp import Client, FastMCP
from livekit.api import AccessToken, VideoGrants
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from . import agent
from .config import ROOT, Settings
from .config import settings as default_settings
from .effects import Registry
from .engine import Engine, UndoMiddleware, calling_agent, current_agent
from .infer import Inferrer, grok_brain, grok_cli_brain
from .journal import Bus, Journal, now_iso, public

VOICE_ROOM = "strgz-demo"

# Real wrappers are added here as they land; each is skipped until its credentials are in .env.
SERVICES = ["calendar", "gmail", "mailpit", "slack", "github", "stripe_"]

INSTRUCTIONS = (
    "Every tool call goes through Strg+Z, an undo layer. Act normally; the user can rewind anything. "
    "Emails are held briefly before they really send. Some irreversible actions ask a human first: "
    "if a call says it was blocked, tell the user it did not happen."
)


@dataclass
class World:
    mcp: FastMCP
    engine: Engine
    journal: Journal
    bus: Bus
    mounted: list[str]
    llm: Any = None  # OpenAI-compatible client for the agent loop; None without XAI_API_KEY
    model: str = ""
    cli_agent: bool = False  # True when running via local `grok` Build CLI without XAI_API_KEY


def add_self_undo_tools(root: FastMCP, engine: Engine) -> None:
    """Undo as a tool for the agent itself: it can see what it did and take back its own mistakes."""

    @root.tool(name="strgz_my_actions", annotations={"readOnlyHint": True})
    def my_actions(limit: int = 20) -> dict:
        """List the actions you took through Strg+Z, newest first, with the id of each.

        Use it when you suspect one of your earlier actions was wrong (wrong person, client, channel,
        amount or date). Only your own actions are listed."""
        return {"actions": engine.own_actions(calling_agent(), max(1, min(limit, 50)))}

    @root.tool(name="strgz_undo")
    async def undo(action_id: int) -> dict:
        """Take back one of your own actions by its id from strgz_my_actions.

        The undo is verified by re-reading the app. If a person changed the object after you, it is not
        undone (status "conflict"): leave it and tell the user. You can't undo anyone else's actions."""
        return await engine.undo_own(calling_agent(), action_id)


def build_world(cfg: Settings) -> World:
    bus = Bus()
    journal = Journal(cfg.path(cfg.strgz_db), bus)
    registry = Registry()
    engine = Engine(journal, registry, cfg.strgz_hold_seconds, cfg.strgz_confirm_timeout)
    root = FastMCP("strgz", instructions=INSTRUCTIONS, middleware=[UndoMiddleware(engine)])
    engine.mcp = root
    add_self_undo_tools(root, engine)
    use_cli = not cfg.xai_api_key and cfg.strgz_use_grok_cli and agent.grok_cli_available()
    if cfg.xai_api_key:
        engine.inferrer = Inferrer(grok_brain(cfg.xai_api_key, cfg.xai_base_url, cfg.xai_model), engine.call)
    elif use_cli:
        engine.inferrer = Inferrer(grok_cli_brain(), engine.call)
    mounted = []
    names = (["demo"] if cfg.strgz_demo else []) + SERVICES
    for name in names:
        try:
            mod = importlib.import_module(f".services.{name}", __package__)
        except ModuleNotFoundError as e:
            if e.name and e.name.endswith(f"services.{name}"):
                continue  # wrapper not written yet
            raise
        if not mod.configured():
            continue
        ns = name.rstrip("_")
        root.mount(mod.mcp, namespace=ns)
        registry.add(ns, mod.EFFECTS, mod.READS)
        mounted.append(ns)
    if "demo" in mounted:
        from .services import demo as demo_svc

        def publish_world() -> None:
            bus.publish("world", demo_world_payload(journal, cfg))

        demo_svc.on_change(publish_world)
    if cfg.strgz_board:  # third-party: mounted, but nothing registered, so its undo has to be inferred
        from .thirdparty import board

        root.mount(board.mcp, namespace="board")
        board.on_change(lambda snap: bus.publish("board", snap))
        mounted.append("board")
    return World(root, engine, journal, bus, mounted, agent.grok(cfg), cfg.xai_model, cli_agent=use_cli)


def mailpit_summary(api_url: str) -> dict[str, Any] | None:
    """Best-effort Mailpit inbox summary for the second-screen grid. Never raises."""
    if not api_url:
        return None
    url = api_url.rstrip("/") + "/api/v1/messages"
    try:
        with urllib.request.urlopen(url, timeout=1.5) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return {"ok": False, "total": 0, "messages": []}
    raw = data.get("messages") or data.get("Messages") or []
    messages = []
    for m in raw[:20]:
        frm = m.get("From")
        messages.append({
            "id": m.get("ID") or m.get("Id") or "",
            "from": frm.get("Address") if isinstance(frm, dict) else frm,
            "to": [
                (t.get("Address") if isinstance(t, dict) else t)
                for t in (m.get("To") or [])
            ],
            "subject": m.get("Subject") or "",
            "created": m.get("Created") or m.get("Date") or "",
        })
    return {"ok": True, "total": data.get("total", data.get("Total", len(messages))), "messages": messages}


def demo_world_payload(journal: Journal, cfg: Settings) -> dict[str, Any]:
    """Live demo.WORLD plus hold_until on drafts and optional Mailpit inbox."""
    from .services import demo as demo_svc

    snap = demo_svc.snapshot()
    holds: dict[str, str | None] = {}
    for row in journal.all():
        if row.get("status") != "held":
            continue
        result = row.get("result") or {}
        draft_id = result.get("draft_id") if isinstance(result, dict) else None
        if draft_id:
            holds[draft_id] = row.get("hold_until")
    snap["drafts"] = [{**d, "hold_until": holds.get(d["draft_id"])} for d in snap["drafts"]]
    snap["mailpit"] = mailpit_summary(cfg.mailpit_api_url)
    snap["hold_seconds"] = cfg.strgz_hold_seconds
    return snap


class BearerGuard:
    """Optional bearer token on /mcp, so only your Grok Bot connector can drive the proxy."""

    def __init__(self, app, token: str):
        self.app, self.token = app, token

    async def __call__(self, scope, receive, send):
        if self.token and scope["type"] == "http":
            headers = dict(scope.get("headers") or [])
            if headers.get(b"authorization", b"").decode() != f"Bearer {self.token}":
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"text/plain")]})
                await send({"type": "http.response.body", "body": b"unauthorized"})
                return
        await self.app(scope, receive, send)


class RewindBody(BaseModel):
    to_id: int


class ConflictBody(BaseModel):
    choice: str


class ConfirmBody(BaseModel):
    approve: bool


class DemoBody(BaseModel):
    kind: str


class EditEventBody(BaseModel):
    title: str


class AgentBody(BaseModel):
    card: int | None = None
    text: str | None = None
    wait: bool = False  # true: answer once Grok has finished, with every step


DEMO_CALLS = {
    "event": ("demo_create_event", {"title": "Coffee with Anna", "when": "tomorrow 09:00", "guests": ["anna@example.com"]}),
    "post": ("demo_post_message", {"channel": "#team", "text": "Stand-up: shipped the undo proxy"}),
    "payment": ("demo_charge", {"amount_eur": 20.0, "customer": "Muster GmbH"}),
    "email": ("demo_send_email", {"to": "landlord@example.com", "subject": "Heating is broken", "body": "Hi, ..."}),
    "card": ("board_create_card", {"title": "Ship Strg+Z", "column": "To do"}),
}


def create_app(cfg: Settings | None = None) -> FastAPI:
    cfg = cfg or default_settings
    w = build_world(cfg)
    mcp_app = w.mcp.http_app(path="/mcp")

    @asynccontextmanager
    async def lifespan(app):
        async with mcp_app.lifespan(app):
            yield

    app = FastAPI(title="Strg+Z", lifespan=lifespan)
    app.state.world = w

    @app.get("/api/health")
    def health():
        return {"ok": True, "services": w.mounted, "now": now_iso()}

    @app.get("/api/actions")
    def actions():
        return {"actions": [public(r) for r in w.journal.all()], "now": now_iso()}

    @app.post("/api/rewind")
    async def rewind(body: RewindBody):
        return {"results": await w.engine.rewind(body.to_id)}

    @app.post("/api/conflict/{id}")
    async def conflict(id: int, body: ConflictBody):
        if body.choice not in ("keep", "overwrite"):
            raise HTTPException(400, "choice must be keep or overwrite")
        return await w.engine.resolve_conflict(id, body.choice)

    @app.post("/api/confirm/{id}")
    def confirm(id: int, body: ConfirmBody):
        return w.engine.confirm(id, body.approve)

    @app.post("/api/release/{id}")
    async def release(id: int):
        """End a hold now (stage: show a red email on purpose)."""
        return await w.engine.release(id)

    runs = itertools.count(1)
    running: set[asyncio.Task] = set()

    async def run_agent(run_id: int, n: int | None, text: str) -> dict:
        def on_step(step: agent.Step) -> None:
            w.bus.publish("agent", {"run": run_id, "state": "step", "card": n, "tool": step.tool, "ok": step.ok})

        w.bus.publish("agent", {"run": run_id, "state": "started", "card": n, "text": text})
        token = current_agent.set(agent.AGENT)
        try:
            if w.llm is not None:
                async with Client(w.mcp) as client:
                    run = await agent.run_task(text, client, w.llm, w.model, on_step=on_step)
            else:
                run = await agent.run_task_cli(text)
        except Exception as e:
            w.bus.publish("agent", {"run": run_id, "state": "failed", "card": n, "error": str(e)})
            raise
        finally:
            current_agent.reset(token)
        w.bus.publish("agent", {"run": run_id, "state": "finished", "card": n, "reply": run.reply})
        return {"run": run_id, "card": n, "state": "finished", **asdict(run)}

    @app.get("/api/agent/cards")
    def agent_cards():
        return {"cards": [asdict(c) for c in agent.load_cards()], "ready": w.llm is not None or w.cli_agent}

    @app.post("/api/agent/run")
    async def agent_run(body: AgentBody):
        if w.llm is None and not w.cli_agent:
            raise HTTPException(503, "XAI_API_KEY is not set (or set STRGZ_USE_GROK_CLI=1)")
        if body.card is not None:
            try:
                text = agent.card(body.card).prompt
            except KeyError as e:
                raise HTTPException(404, str(e)) from e
        elif body.text:
            text = body.text
        else:
            raise HTTPException(400, "give a card number or a text")
        run_id = next(runs)
        task = asyncio.create_task(run_agent(run_id, body.card, text))
        running.add(task)
        task.add_done_callback(running.discard)
        if body.wait:
            return await task
        return {"run": run_id, "card": body.card, "state": "started", "text": text}

    @app.get("/api/board")
    def board_state():
        """Live project board (unknown third-party tool) for the judge UI."""
        if "board" not in w.mounted:
            raise HTTPException(404, "board is off (STRGZ_BOARD=0)")
        from .thirdparty import board

        return board.snapshot()

    @app.get("/api/demo/world")
    def demo_world():
        """Live second-screen snapshot of the in-memory demo world (+ Mailpit if configured)."""
        if "demo" not in w.mounted:
            raise HTTPException(404, "demo service is off (STRGZ_DEMO=0)")
        return demo_world_payload(w.journal, cfg)

    @app.post("/api/demo/edit-event/{event_id}")
    def demo_edit_event(event_id: str, body: EditEventBody):
        """Judge edits a calendar title as a human — next rewind hits UNDO_CONFLICT."""
        if "demo" not in w.mounted:
            raise HTTPException(404, "demo service is off (STRGZ_DEMO=0)")
        from .services import demo

        if event_id not in demo.WORLD["events"]:
            raise HTTPException(404, f"no event {event_id}")
        demo.person_edits_event(event_id, body.title)
        return demo.WORLD["events"][event_id]

    @app.post("/api/demo/act")
    async def demo_act(body: DemoBody):
        if body.kind == "card":
            if "board" not in w.mounted:
                raise HTTPException(404, "board is off (STRGZ_BOARD=0)")
        elif "demo" not in w.mounted:
            raise HTTPException(404, "demo service is off (STRGZ_DEMO=0)")
        from .services import demo

        if body.kind == "person_edit":  # a human renames the newest live event, outside the agent
            live = [r for r in w.journal.in_effect_after(0) if r["tool"] == "demo_create_event"]
            if not live:
                raise HTTPException(409, "no live event to edit")
            demo.person_edits_event(live[0]["result"]["id"], "Coffee with Anna (moved to 10:00)")
            return {"edited": live[0]["id"]}
        if body.kind not in DEMO_CALLS:
            raise HTTPException(400, f"kind must be one of {[*DEMO_CALLS, 'person_edit']}")
        tool, args = DEMO_CALLS[body.kind]
        token = current_agent.set("demo")
        try:
            r = await w.mcp.call_tool(tool, args)
        finally:
            current_agent.reset(token)
        return r.structured_content

    @app.post("/api/reset")
    def reset():
        for t in w.engine.holds.values():
            t.cancel()
        w.engine.holds.clear()
        w.journal.clear()
        if "demo" in w.mounted:
            from .services import demo

            demo.reset()
        if "board" in w.mounted:
            from .thirdparty import board

            board.reset()
        return {"ok": True}

    @app.get("/api/events")
    async def events(request: Request):
        q = w.bus.subscribe()

        async def gen():
            try:
                yield {"event": "hello", "data": json.dumps({"now": now_iso()})}
                while not await request.is_disconnected():
                    try:
                        ev, data = await asyncio.wait_for(q.get(), timeout=10)
                    except TimeoutError:
                        continue
                    yield {"event": ev, "data": json.dumps(data)}
            finally:
                w.bus.unsubscribe(q)

        return EventSourceResponse(
            gen(),
            ping=15,
            headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
        )

    @app.post("/api/voice/token")
    def voice_token():
        """Mint a short-lived LiveKit JWT so the browser can join room strgz-demo."""
        if not (cfg.livekit_url and cfg.livekit_api_key and cfg.livekit_api_secret):
            raise HTTPException(503, "LiveKit is not configured (LIVEKIT_URL / API key / secret)")
        identity = f"web-{uuid4().hex[:10]}"
        token = (
            AccessToken(cfg.livekit_api_key, cfg.livekit_api_secret)
            .with_identity(identity)
            .with_name("Judge")
            .with_grants(
                VideoGrants(
                    room_join=True,
                    room=VOICE_ROOM,
                    can_publish=True,
                    can_subscribe=True,
                    can_publish_data=True,
                )
            )
            .to_jwt()
        )
        return {"url": cfg.livekit_url, "token": token, "room": VOICE_ROOM}

    dist = ROOT / "web" / "dist"
    if (dist / "index.html").is_file():
        if (dist / "assets").is_dir():
            app.mount("/assets", StaticFiles(directory=dist / "assets"), name="web-assets")

        @app.get("/", include_in_schema=False)
        def spa_index():
            return FileResponse(dist / "index.html")

        if (dist / "favicon.svg").is_file():

            @app.get("/favicon.svg", include_in_schema=False)
            def spa_favicon():
                return FileResponse(dist / "favicon.svg")

    app.mount("/", BearerGuard(mcp_app, cfg.strgz_connector_token))
    return app
