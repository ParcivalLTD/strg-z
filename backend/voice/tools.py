"""HTTP helpers the voice agent uses to drive Strg+Z (testable without Mazed)."""

from __future__ import annotations

import json
from typing import Any

import httpx

DEFAULT_API = "http://127.0.0.1:8000"


def _client(base_url: str = DEFAULT_API, client: httpx.AsyncClient | None = None) -> httpx.AsyncClient:
    if client is not None:
        return client
    return httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=60.0)


async def run_task(
    instruction: str,
    *,
    base_url: str = DEFAULT_API,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Speak a task aloud → POST /api/agent/run and wait for Grok to finish."""
    own = client is None
    c = _client(base_url, client)
    try:
        r = await c.post("/api/agent/run", json={"text": instruction, "wait": True})
        if r.status_code == 503:
            return "The agent loop is not ready (no XAI_API_KEY / Grok CLI)."
        r.raise_for_status()
        data = r.json()
        reply = data.get("reply") or "Done."
        steps = data.get("steps") or []
        if not steps:
            return str(reply)
        tools = ", ".join(s.get("tool", "?") for s in steps)
        return f"{reply} Tools used: {tools}."
    except httpx.HTTPError as e:
        return f"Could not run the task: {e}"
    finally:
        if own:
            await c.aclose()


async def list_recent(
    limit: int = 6,
    *,
    base_url: str = DEFAULT_API,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Summarise the newest journal rows for spoken readout."""
    own = client is None
    c = _client(base_url, client)
    try:
        r = await c.get("/api/actions")
        r.raise_for_status()
        actions: list[dict[str, Any]] = r.json().get("actions") or []
        if not actions:
            return "Nothing on the timeline yet."
        recent = actions[-max(1, min(limit, 20)) :]
        lines = []
        for a in recent:
            lines.append(
                f"#{a['id']} {a.get('title') or a.get('tool')} — "
                f"{a.get('colour')} {a.get('status')}"
            )
        return f"Recent actions ({len(lines)}): " + "; ".join(lines) + "."
    except httpx.HTTPError as e:
        return f"Could not list actions: {e}"
    finally:
        if own:
            await c.aclose()


async def rewind(
    to_id: int = 0,
    *,
    base_url: str = DEFAULT_API,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Rewind the journal to to_id (0 = everything since the judge sat down)."""
    own = client is None
    c = _client(base_url, client)
    try:
        r = await c.post("/api/rewind", json={"to_id": to_id})
        r.raise_for_status()
        results: list[dict[str, Any]] = r.json().get("results") or []
        if not results:
            return "Nothing to undo."
        undone = [a for a in results if a.get("status") in ("undone", "compensated", "blocked")]
        conflicts = [a for a in results if a.get("status") == "conflict"]
        reds = [a for a in results if a.get("colour") == "red" and a.get("status") in ("pending", "compensated")]
        parts = [f"Rewound {len(results)} action(s)."]
        if undone:
            titles = ", ".join((a.get("title") or a.get("tool") or f"#{a['id']}") for a in undone[:6])
            parts.append(f"Undone: {titles}.")
        if conflicts:
            parts.append(
                f"{len(conflicts)} conflict(s) — someone changed something after the agent; ask keep or overwrite."
            )
        if reds:
            parts.append(f"{len(reds)} red item(s) need attention.")
        return " ".join(parts)
    except httpx.HTTPError as e:
        return f"Could not rewind: {e}"
    finally:
        if own:
            await c.aclose()


async def confirm_action(
    action_id: int,
    approve: bool,
    *,
    base_url: str = DEFAULT_API,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Answer a pending red ask-first action."""
    own = client is None
    c = _client(base_url, client)
    try:
        r = await c.post(f"/api/confirm/{action_id}", json={"approve": approve})
        r.raise_for_status()
        a = r.json()
        verb = "allowed" if approve else "blocked"
        return f"Action #{a.get('id', action_id)} {verb}; status is now {a.get('status')}."
    except httpx.HTTPError as e:
        return f"Could not confirm action #{action_id}: {e}"
    finally:
        if own:
            await c.aclose()


async def resolve_conflict(
    action_id: int,
    choice: str,
    *,
    base_url: str = DEFAULT_API,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Resolve a conflict row with keep or overwrite."""
    choice = choice.strip().lower()
    if choice not in ("keep", "overwrite"):
        return 'Choice must be "keep" or "overwrite".'
    own = client is None
    c = _client(base_url, client)
    try:
        r = await c.post(f"/api/conflict/{action_id}", json={"choice": choice})
        r.raise_for_status()
        a = r.json()
        return f"Conflict on #{a.get('id', action_id)} resolved with {choice}; status is now {a.get('status')}."
    except httpx.HTTPError as e:
        return f"Could not resolve conflict #{action_id}: {e}"
    finally:
        if own:
            await c.aclose()


def alert_for_action(action: dict[str, Any]) -> str | None:
    """One-shot spoken prompt when a pending red or conflict lands on the journal."""
    status = action.get("status")
    title = action.get("title") or action.get("tool") or f"action #{action.get('id')}"
    if status == "pending":
        return (
            f"Hold on — {title} cannot be taken back. "
            "Ask the user whether to allow it or block it, then call confirm_action."
        )
    if status == "conflict":
        return (
            f"Someone changed {title} after the agent acted. "
            "Ask whether to keep their version or overwrite it, then call resolve_conflict."
        )
    return None


def parse_sse_chunk(buffer: str) -> tuple[list[tuple[str, Any]], str]:
    """Parse complete SSE events from a text buffer; return (events, remainder)."""
    events: list[tuple[str, Any]] = []
    while "\n\n" in buffer:
        block, buffer = buffer.split("\n\n", 1)
        event_name = "message"
        data_lines: list[str] = []
        for line in block.split("\n"):
            if line.startswith("event:"):
                event_name = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
        if not data_lines:
            continue
        raw = "\n".join(data_lines)
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        events.append((event_name, payload))
    return events, buffer
