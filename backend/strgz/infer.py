"""Undo for tools nobody wrote an undo for: Grok proposes a read and a reverse call, the re-read proves it.

Two questions go to Grok around a call to a tool the proxy has never seen:
1. before the call: which read-only tool shows the state this call will change? The proxy reads it twice
   (it must be stable) and keeps it as the snapshot.
2. after the call: which call reverses it? Grok sees the arguments, the result and the snapshot.

Grok only proposes; the proxy checks. The read must be a tool the service declares read-only, it must
actually show the change (state after the call != snapshot), and on rewind the engine's re-read must equal
the snapshot exactly, or the row is `failed`. A wrong guess shows red; it can never look verified.
"""

import asyncio
import json
import re
import shutil
import tempfile
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from openai import AsyncOpenAI

Brain = Callable[[list[dict]], Awaitable[dict]]  # chat messages -> the model's JSON answer

# Empty cwd outside the repo so Grok CLI does not load project skills / .grok/config.toml / MCP.
_INFER_CWD: Path | None = None


def _infer_cwd() -> Path:
    global _INFER_CWD
    if _INFER_CWD is None:
        _INFER_CWD = Path(tempfile.mkdtemp(prefix="strgz-infer-"))
    return _INFER_CWD

INFERRED_NOTE = "Undo inferred by Grok, not written by hand: rewind re-reads to prove it"

BEFORE = """You plan undo steps for Strg+Z, a proxy that lets a user rewind what an AI agent did in real apps.
An agent is about to call a tool that nobody wrote an undo for. Pick ONE call to a read-only tool that
returns the part of the world this call will change. The proxy snapshots it now; after an undo it reads it
again and only calls the undo proven if both readings are identical.

Rules:
- Use only values known before the call runs (its arguments). You will not see its result.
- If the call changes one existing object, read that object. If it creates something, read the collection
  the new item will appear in, as narrowly as the arguments allow.
- The read must show this change, and must not change on its own.

Reply with JSON only:
{"read": {"tool": "<one of read_only_tools>", "args": {...}}, "why": "<one sentence>"}
or {"read": null, "why": "<one sentence>"} if no read-only tool shows this change."""

AFTER = """You plan undo steps for Strg+Z, a proxy that lets a user rewind what an AI agent did in real apps.
The agent's call below has now run. Pick ONE call that reverses it exactly: after it, calling `read` must
return `state_before` again, field for field.

Rules:
- Take ids from `result` and old values from `state_before`.
- Prefer a true reverse (delete what was created, set the old value back). Hiding or archiving only counts
  if `read` would then return `state_before`.
- Never pick a call that notifies, emails or charges anyone.

Reply with JSON only:
{"undo": {"tool": "<one of undo_tools>", "args": {...}}, "label": "<short imperative, e.g. Delete card>",
 "title": "<one-line summary of what the agent did, e.g. Board: add card “Ship it” to To do>"}
or {"undo": null, "label": "", "title": "<summary>", "why": "<one sentence>"} if nothing reverses it."""


def grok_brain(api_key: str, base_url: str, model: str) -> Brain:
    client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def ask(messages: list[dict]) -> dict:
        r = await client.chat.completions.create(model=model, messages=messages, temperature=0,
                                                 response_format={"type": "json_object"})
        return json.loads(r.choices[0].message.content or "{}")

    return ask


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _extract_json(raw: str) -> dict:
    text = _FENCE.sub("", raw.strip()).strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            raise InferenceError(f"Grok CLI did not return JSON: {raw[:200]!r}") from None
        parsed = json.loads(m.group(0))
    if not isinstance(parsed, dict):
        raise InferenceError(f"Grok CLI returned {type(parsed).__name__}, expected dict")
    return parsed


def grok_cli_brain(binary: str | None = None, timeout: float = 30.0) -> Brain:
    """Use the signed-in Grok Build CLI (`grok -p`) when no standalone XAI_API_KEY is available."""
    exe = binary or shutil.which("grok")
    if not exe:
        raise InferenceError("grok CLI not found on PATH")

    async def ask(messages: list[dict]) -> dict:
        system = "\n\n".join(m["content"] for m in messages if m.get("role") == "system")
        user = "\n\n".join(m["content"] for m in messages if m.get("role") != "system")
        proc = await asyncio.create_subprocess_exec(
            exe, "-p", user, "--system-prompt", system,
            "--tools", "", "--no-memory", "--disable-web-search", "--max-turns", "1",
            "--output-format", "json",
            cwd=str(_infer_cwd()),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except TimeoutError as e:
            proc.kill()
            raise InferenceError(f"Grok CLI timed out after {timeout}s") from e
        if proc.returncode != 0:
            raise InferenceError(f"Grok CLI exited {proc.returncode}: {stderr.decode(errors='replace')[:200]}")
        envelope = json.loads(stdout.decode(errors="replace") or "{}")
        content = envelope.get("result") or envelope.get("text") or ""
        return _extract_json(content)

    return ask


class InferenceError(Exception):
    pass


@dataclass
class Snapshot:
    read: dict | None = None  # {"tool", "args"}
    before: dict | None = None
    problem: str | None = None  # why there is no usable snapshot


@dataclass
class Inferred:
    title: str
    colour: str
    note: str
    undo: dict | None = None  # {"tool", "args", "label", "compensating"}
    read: dict | None = None
    expect: dict | None = None
    after: dict | None = None

    @classmethod
    def red(cls, title: str, why: str) -> "Inferred":
        return cls(title=title, colour="red", note=f"No undo: {why}")


def _pick(proposal, allowed: set[str]) -> dict | None:
    if not proposal:
        return None
    if not isinstance(proposal, dict) or proposal.get("tool") not in allowed \
            or not isinstance(proposal.get("args") or {}, dict):
        raise InferenceError(f"Grok proposed {proposal!r}, which is not one of {sorted(allowed)}")
    return {"tool": proposal["tool"], "args": proposal.get("args") or {}}


def _show(tools: list[dict]) -> list[dict]:
    return [{"name": t["name"], "description": t["description"], "input_schema": t["input_schema"]}
            for t in tools]


class Inferrer:
    """`tools` passed to each step are the called tool's siblings on the same server:
    {"name", "description", "input_schema", "read_only"}."""

    def __init__(self, brain: Brain, call: Callable[[dict], Awaitable[dict]]):
        self.brain, self.call = brain, call

    async def _ask(self, system: str, payload: dict) -> dict:
        answer = await self.brain([{"role": "system", "content": system},
                                   {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])
        if not isinstance(answer, dict):
            raise InferenceError(f"Grok answered {answer!r}, not a JSON object")
        return answer

    async def snapshot(self, tool: str, args: dict, tools: list[dict]) -> Snapshot:
        reads = [t for t in tools if t["read_only"]]
        if not reads:
            return Snapshot(problem="this service declares no read-only tool, so no undo could be proven")
        answer = await self._ask(BEFORE, {"call": {"tool": tool, "args": args}, "read_only_tools": _show(reads)})
        read = _pick(answer.get("read"), {t["name"] for t in reads})
        if read is None:
            return Snapshot(problem=f"Grok found no read that shows this change ({answer.get('why', '')})")
        first, second = await self.call(read), await self.call(read)
        if first != second:
            return Snapshot(problem=f"{read['tool']} changes on its own, so it can't prove an undo")
        return Snapshot(read=read, before=first)

    async def plan(self, tool: str, args: dict, result: dict, snap: Snapshot, tools: list[dict]) -> Inferred:
        if snap.read is None:
            return Inferred.red(tool, snap.problem or "no snapshot")
        after = await self.call(snap.read)
        if after == snap.before:
            return Inferred.red(tool, f"{snap.read['tool']} doesn't show this change, so no undo could be proven")
        writes = [t for t in tools if not t["read_only"]]
        answer = await self._ask(AFTER, {"call": {"tool": tool, "args": args}, "result": result,
                                         "read": snap.read, "state_before": snap.before, "state_after": after,
                                         "undo_tools": _show(writes)})
        title = str(answer.get("title") or tool)[:140]
        undo = _pick(answer.get("undo"), {t["name"] for t in writes})
        if undo is None:
            return Inferred.red(title, f"Grok found nothing that reverses it ({answer.get('why', '')})")
        label = str(answer.get("label") or f"Call {undo['tool']}")[:80]
        return Inferred(title=title, colour="green", note=INFERRED_NOTE,
                        undo={**undo, "label": label, "compensating": False},
                        read=snap.read, expect=snap.before, after=after)
