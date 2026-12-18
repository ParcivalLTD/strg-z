"""LiveKit voice agent worker powered by Mazed Percept-1.

Joins room ``strgz-demo``, exposes Strg+Z tools, and proactively speaks when a
pending red action or conflict lands on ``GET /api/events``.

Prereqs::

    scripts/install_mazed.sh
    # LIVEKIT_* + MAZED_API_KEY in .env; FastAPI on :8000

Run::

    cd backend && uv run python -m voice.agent dev
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    cli,
    function_tool,
)
from livekit.plugins import mazed

from voice import tools

log = logging.getLogger("strgz.voice")

ROOT = Path(__file__).resolve().parents[2]
ROOM = "strgz-demo"
API = os.environ.get("STRGZ_API", tools.DEFAULT_API).rstrip("/")

load_dotenv(ROOT / ".env")


@function_tool
async def run_task(instruction: str) -> str:
    """Run a spoken task through the Strg+Z Grok agent loop (waits until finished).

    Args:
        instruction: what the judge said to do, in plain English
    """
    return await tools.run_task(instruction, base_url=API)


@function_tool
async def list_recent(limit: int = 6) -> str:
    """List the newest actions on the Strg+Z timeline with ids, titles, colours and statuses.

    Args:
        limit: how many recent rows to summarise (default 6)
    """
    return await tools.list_recent(limit, base_url=API)


@function_tool
async def rewind(to_id: int = 0) -> str:
    """Undo actions newer than to_id. Use to_id=0 to undo everything since the judge sat down.

    Args:
        to_id: keep actions up to this id; 0 means rewind everything
    """
    return await tools.rewind(to_id, base_url=API)


@function_tool
async def confirm_action(action_id: int, approve: bool) -> str:
    """Allow or block a pending red ask-first action.

    Args:
        action_id: journal id of the pending action
        approve: true to allow it, false to block it
    """
    return await tools.confirm_action(action_id, approve, base_url=API)


@function_tool
async def resolve_conflict(action_id: int, choice: str) -> str:
    """Resolve a conflict after a human changed an object the agent had acted on.

    Args:
        action_id: journal id of the conflict row
        choice: "keep" to keep the human's version, or "overwrite" to restore the agent's
    """
    return await tools.resolve_conflict(action_id, choice, base_url=API)


INSTRUCTIONS = (
    "You are Strg+Z's voice co-pilot, speaking with the hackathon judge. "
    "You control an undo proxy for AI agents acting in real apps. "
    "Keep replies short and conversational; never use markdown or emojis. "
    "When the judge gives a task, call run_task. "
    "When they ask what happened, call list_recent. "
    "When they say undo / rewind / take it back / undo everything since I sat down, call rewind "
    "(to_id=0 for everything). "
    "When a red action needs a yes/no, ask aloud and call confirm_action. "
    "When there is a conflict, ask keep or overwrite and call resolve_conflict. "
    "Keyterms: Strg+Z, Mazed, Percept-1, LiveKit, Grok, Slack, Stripe, GitHub."
)

VOICE_TOOLS = [run_task, list_recent, rewind, confirm_action, resolve_conflict]


async def watch_events(session: AgentSession, stop: asyncio.Event) -> None:
    """Background SSE client: speak up when a pending red or conflict appears."""
    announced: set[tuple[int, str]] = set()
    backoff = 1.0
    while not stop.is_set():
        try:
            async with (
                httpx.AsyncClient(timeout=None) as client,
                client.stream("GET", f"{API}/api/events") as resp,
            ):
                resp.raise_for_status()
                backoff = 1.0
                buf = ""
                async for chunk in resp.aiter_text():
                    if stop.is_set():
                        return
                    buf += chunk
                    events, buf = tools.parse_sse_chunk(buf)
                    for name, data in events:
                        if name != "action" or not isinstance(data, dict):
                            continue
                        aid = data.get("id")
                        status = data.get("status")
                        if aid is None or status not in ("pending", "conflict"):
                            continue
                        key = (int(aid), str(status))
                        if key in announced:
                            continue
                        announced.add(key)
                        prompt = tools.alert_for_action(data)
                        if not prompt:
                            continue
                        log.info("proactive alert for #%s %s", aid, status)
                        try:
                            await session.generate_reply(instructions=prompt)
                        except Exception:
                            log.exception("failed to speak alert for #%s", aid)
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001 — reconnect on any transport/API failure
            if stop.is_set():
                return
            log.warning("SSE listener error: %s; retry in %.1fs", e, backoff)
            try:
                await asyncio.wait_for(stop.wait(), timeout=backoff)
                return
            except TimeoutError:
                backoff = min(backoff * 2, 15.0)


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    ctx.log_context_fields = {"room": ctx.room.name}
    await ctx.connect()

    session = AgentSession(
        llm=mazed.realtime.RealtimeModel(
            voice="sophie",
            keyterms=["Strg+Z", "Mazed", "Percept-1", "LiveKit", "Grok", "rewind"],
        )
    )
    stop = asyncio.Event()
    watcher = asyncio.create_task(watch_events(session, stop), name="strgz-sse")

    async def _cleanup() -> None:
        stop.set()
        watcher.cancel()
        try:
            await watcher
        except asyncio.CancelledError:
            pass

    ctx.add_shutdown_callback(_cleanup)

    await session.start(
        agent=Agent(instructions=INSTRUCTIONS, tools=VOICE_TOOLS),
        room=ctx.room,
    )
    await session.generate_reply(
        instructions=(
            "Greet the judge briefly as Strg+Z's voice. "
            "Say they can speak a task, ask what happened, or say "
            "'undo everything since I sat down'."
        )
    )


if __name__ == "__main__":
    cli.run_app(server)
