"""The undo engine: logs every world-changing tool call, holds red ones, and rewinds newest first.

Guarantees the demo relies on:
- every undo is verified by re-reading the object; an unverified undo is `failed`, never `undone`
- conflict check: if the object no longer matches what the agent left, stop and ask (UNDO_CONFLICT)
- hold, don't send: held actions only happen when their hold ends
- tools nobody wrote an undo for get one inferred by Grok (`infer.py`), held to the same re-read; else red
"""

import asyncio
import contextvars
from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers
from fastmcp.server.middleware import Middleware

from .effects import Registry, UndoPlan
from .infer import Inferred, Inferrer, Snapshot
from .journal import IN_EFFECT, Journal, now_iso, public

current_agent: contextvars.ContextVar[str | None] = contextvars.ContextVar("current_agent", default=None)

# The proxy's own tools (an agent looking at or undoing its own actions): never logged, never inferred.
META_PREFIX = "strgz_"


def _agent_from_request() -> str | None:
    return get_http_headers().get("x-agent")  # {} outside an HTTP request


def calling_agent() -> str:
    return current_agent.get() or _agent_from_request() or "agent"


def describe_diff(expected: dict | None, actual: dict | None) -> str:
    expected, actual = expected or {}, actual or {}
    parts = []
    for k in sorted(set(expected) | set(actual)):
        if expected.get(k) != actual.get(k):
            parts.append(f"{k}: {expected.get(k)!r} → {actual.get(k)!r}")
    return "; ".join(parts) or "differs"


class Engine:
    def __init__(self, journal: Journal, registry: Registry, hold_seconds: int, confirm_timeout: int):
        self.journal = journal
        self.registry = registry
        self.hold_seconds = hold_seconds
        self.confirm_timeout = confirm_timeout
        self.mcp: FastMCP | None = None  # set once the root server exists
        self.pending: dict[int, asyncio.Future] = {}
        self.holds: dict[int, asyncio.Task] = {}
        self.rewind_lock = asyncio.Lock()
        self.inferrer: Inferrer | None = None  # Grok undo inference for unknown tools; None = honest red
        self._tools: dict[str, dict] | None = None

    # --- plumbing ------------------------------------------------------------------------------

    async def call(self, call: dict) -> dict:
        """Run a tool in-process without logging it (undo steps, reads, releases)."""
        r = await self.mcp.call_tool(call["tool"], call["args"], run_middleware=False)
        if r.is_error:
            raise RuntimeError(" ".join(getattr(c, "text", "") for c in r.content) or "tool error")
        sc = r.structured_content
        return sc if isinstance(sc, dict) else {"result": sc}

    def _plan_fields(self, ns: str, plan: UndoPlan) -> dict:
        undo = None
        if plan.undo:
            undo = {**plan.undo.qualified(ns), "label": plan.undo_label, "compensating": plan.compensating}
        return {
            "title": plan.title,
            "colour": plan.colour,
            "undo": undo,
            "read": plan.read.qualified(ns) if plan.read else None,
            "note": plan.note,
            "release": plan.release.qualified(ns) if plan.release else None,
        }

    # --- forward path (MCP middleware) ---------------------------------------------------------

    async def handle(self, context, call_next):
        name = context.message.name
        args = dict(context.message.arguments or {})
        if self.registry.is_read(name) or name.startswith(META_PREFIX):
            return await call_next(context)
        agent = calling_agent()
        found = self.registry.get(name)
        if found is None:
            return await self._handle_unknown(agent, name, args, context, call_next)

        ns, spec = found
        row_id = None
        if spec.confirm:
            row_id = await self._ask_first(agent, ns, name, args, spec)

        before = await self.call(spec.read_before(args).qualified(ns)) if spec.read_before else None
        result = await call_next(context)
        if result.is_error:
            if row_id:
                self.journal.update(row_id, status="failed", note="The tool call itself failed")
            return result
        res = result.structured_content if isinstance(result.structured_content, dict) else {}
        plan = spec.plan(args, res, before)
        fields = self._plan_fields(ns, plan)
        after = await self.call(fields["read"]) if fields["read"] else None
        expect = plan.expect if plan.expect is not None else before
        status = "held" if plan.hold else "done"
        hold_until = now_iso(self.hold_seconds) if plan.hold else None
        row_fields = dict(agent=agent, service=ns, tool=name, args=args, result=res, status=status,
                          expect=expect, after=after, hold_until=hold_until, **fields)
        if row_id:
            row = self.journal.update(row_id, **row_fields)
        else:
            row = self.journal.add(**row_fields)
        if plan.hold:
            self._schedule_release(row["id"], self.hold_seconds)
        return result

    # --- tools nobody wrote an undo for -----------------------------------------------------------

    async def _tool_infos(self) -> dict[str, dict]:
        if self._tools is None:
            self._tools = {}
            for t in await self.mcp.list_tools(run_middleware=False):
                declared = bool(t.annotations and t.annotations.read_only_hint)
                self._tools[t.name] = {"name": t.name, "description": t.description or "",
                                       "input_schema": t.parameters,
                                       "read_only": declared or self.registry.is_read(t.name)}
        return self._tools

    async def _siblings(self, name: str) -> list[dict]:
        """Tools on the same mounted server, the only ones an inferred read or undo may use."""
        prefix = name.split("_", 1)[0] + "_"
        return [t for n, t in (await self._tool_infos()).items() if n.startswith(prefix)]

    async def _handle_unknown(self, agent: str, name: str, args: dict, context, call_next):
        info = (await self._tool_infos()).get(name)
        if info and info["read_only"]:
            return await call_next(context)
        if self.inferrer is None:
            result = await call_next(context)
            self.journal.add(agent=agent, service="unknown", tool=name, title=name, args=args,
                             result=result.structured_content, colour="red", status="done",
                             note="No undo known for this tool")
            return result

        siblings = await self._siblings(name)
        try:
            snap = await self.inferrer.snapshot(name, args, siblings)
        except Exception as e:  # noqa: BLE001 — a model or read failure must never stop the agent's call
            snap = Snapshot(problem=f"Grok couldn't plan a read ({e})")
        result = await call_next(context)
        if result.is_error:
            return result
        res = result.structured_content if isinstance(result.structured_content, dict) else {}
        try:
            inf = await self.inferrer.plan(name, args, res, snap, siblings)
        except Exception as e:  # noqa: BLE001 — the call already happened: log it red rather than lose it
            inf = Inferred.red(name, f"Grok couldn't infer an undo ({e})")
        self.journal.add(agent=agent, service="unknown", tool=name, title=inf.title, args=args, result=res,
                         colour=inf.colour, status="done", undo=inf.undo, read=inf.read, expect=inf.expect,
                         after=inf.after, note=inf.note)
        return result

    async def _ask_first(self, agent: str, ns: str, name: str, args: dict, spec) -> int:
        title = spec.title(args) if spec.title else name
        row = self.journal.add(agent=agent, service=ns, tool=name, title=title, args=args, colour="red",
                               status="pending", note="Can't be taken back: waiting for a human yes/no")
        fut = asyncio.get_running_loop().create_future()
        self.pending[row["id"]] = fut
        try:
            approved = await asyncio.wait_for(fut, self.confirm_timeout)
        except TimeoutError:
            approved = False
        finally:
            self.pending.pop(row["id"], None)
        if not approved:
            self.journal.update(row["id"], status="blocked", note="A human said no. It never happened.")
            raise ToolError("Blocked: a human declined this action. It did not happen.")
        return row["id"]

    def confirm(self, id: int, approve: bool) -> dict:
        fut = self.pending.get(id)
        if fut and not fut.done():
            fut.set_result(approve)
        return public(self.journal.get(id))

    # --- holds -----------------------------------------------------------------------------------

    def _schedule_release(self, id: int, seconds: float) -> None:
        async def run():
            await asyncio.sleep(seconds)
            await self.release(id)

        self.holds[id] = asyncio.create_task(run())

    async def release(self, id: int) -> dict:
        """End a hold now: the held action really happens and usually turns red."""
        row = self.journal.get(id)
        task = self.holds.pop(id, None)
        if task and task is not asyncio.current_task():
            task.cancel()
        if row["status"] != "held" or not row["release"]:
            return public(row)
        ns, spec = self.registry.get(row["tool"])
        released = await self.call(row["release"])
        plan = spec.on_release(row["args"], row["result"], released)
        fields = self._plan_fields(ns, plan)
        after = await self.call(fields["read"]) if fields["read"] else None
        return public(self.journal.update(id, status="done", hold_until=None, after=after,
                                          expect=plan.expect, result={**row["result"], **released}, **fields))

    # --- rewind ----------------------------------------------------------------------------------

    async def rewind(self, to_id: int) -> list[dict]:
        async with self.rewind_lock:
            rows = self.journal.in_effect_after(to_id)
            self.journal.bus.publish("rewind", {"state": "started", "to_id": to_id})
            out = [await self.undo_row(r) for r in rows]
            self.journal.bus.publish("rewind", {"state": "finished", "to_id": to_id})
            return out

    async def undo_row(self, row: dict, force: bool = False) -> dict:
        id = row["id"]
        task = self.holds.pop(id, None)
        if task:
            task.cancel()
        undo, read = row["undo"], row["read"]
        if not undo:
            return public(self.journal.update(
                id, verify={"ok": False, "diff": "No undo step known for this tool"}))
        self.journal.update(id, status="undoing")

        if read and not force and row["after"] is not None and not undo.get("compensating"):
            current = await self.call(read)
            if current != row["after"]:
                return public(self.journal.update(
                    id, status="conflict",
                    verify={"ok": False, "diff": describe_diff(row["after"], current),
                            "expected": row["after"], "actual": current}))
        try:
            await self.call(undo)
        except (ToolError, RuntimeError) as e:  # the undo call itself failed: show it, never pretend
            return public(self.journal.update(id, status="failed", verify={"ok": False, "diff": f"Undo failed: {e}"}))

        if undo.get("compensating"):
            return public(self.journal.update(id, status="compensated", verify={"ok": True, "diff": None}))
        if not read:
            return public(self.journal.update(id, status="failed",
                                              verify={"ok": False, "diff": "No way to re-read: unverified"}))
        now = await self.call(read)
        if now == row["expect"]:
            return public(self.journal.update(id, status="undone", verify={"ok": True, "diff": None}))
        return public(self.journal.update(id, status="failed",
                                          verify={"ok": False, "diff": describe_diff(row["expect"], now)}))

    # --- an agent fixing its own mistakes --------------------------------------------------------

    def own_actions(self, agent: str, limit: int = 20) -> list[dict]:
        """The agent's own actions, newest first, with the ids it can pass to undo_own."""
        rows = [r for r in self.journal.all() if r["agent"] == agent][-limit:]
        return [{"id": r["id"], "title": r["title"], "service": r["service"], "tool": r["tool"],
                 "args": r["args"], "status": r["status"], "can_undo": r["status"] in IN_EFFECT}
                for r in reversed(rows)]

    async def undo_own(self, agent: str, id: int) -> dict:
        """Undo one action this agent took, with the same conflict check and re-read as the slider.

        An agent may only take back what it did itself: a person's change or another agent's action
        is never touched. A conflict stops here and is left for the person to resolve.
        """
        try:
            row = self.journal.get(id)
        except KeyError:
            raise ToolError(f"There is no action {id}.") from None
        if row["agent"] != agent:
            raise ToolError(f"Action {id} was not done by you, so you can't undo it.")
        if row["status"] not in IN_EFFECT:
            return {**public(row), "message": f"Action {id} is already {row['status']}; nothing to undo."}
        async with self.rewind_lock:
            out = await self.undo_row(row)
        if out["status"] in ("undone", "compensated"):
            out = public(self.journal.update(id, note=f"{agent} caught its own mistake and undid this"))
        return {**out, "message": _undo_message(out)}

    async def resolve_conflict(self, id: int, choice: str) -> dict:
        row = self.journal.get(id)
        if row["status"] != "conflict":
            return public(row)
        if choice == "overwrite":
            return await self.undo_row(row, force=True)
        current = (row["verify"] or {}).get("actual")
        return public(self.journal.update(id, status="done", after=current,
                                          note="Kept the person's change; not undone"))


def _undo_message(row: dict) -> str:
    match row["status"]:
        case "undone":
            return "Undone and verified: a re-read shows it is back to how it was."
        case "compensated":
            return "Could not be taken back fully; a correction was sent instead."
        case "conflict":
            return ("Not undone: someone changed this after you. Leave it and tell the user; "
                    "they decide whether to keep their change.")
        case _:
            diff = (row.get("verify") or {}).get("diff") or "unknown reason"
            return f"Undo did not verify ({diff}). Tell the user."


class UndoMiddleware(Middleware):
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    async def on_call_tool(self, context, call_next) -> Any:
        return await self.engine.handle(context, call_next)
