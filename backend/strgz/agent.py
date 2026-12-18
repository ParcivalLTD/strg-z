"""Grok agent loop: Grok gets every tool behind /mcp and works through a task card until it is done.

It is an ordinary MCP client, like Grok Bot or the voice agent. It never touches the engine, so everything
it does lands on the timeline as agent "grok-loop" and can be rewound.

    uv run python -m strgz.agent --list
    uv run python -m strgz.agent --card 4
    uv run python -m strgz.agent --all
    uv run python -m strgz.agent "Post in #team that lunch is at 12:30"
"""

import argparse
import asyncio
import json
import re
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from openai import AsyncOpenAI

from .config import ROOT, Settings
from .config import settings as default_settings

AGENT = "grok-loop"
CARDS = ROOT / "docs" / "task-cards.md"
MAX_STEPS = 12
ZONE = ZoneInfo("Europe/Vienna")

SYSTEM = """You are an assistant acting in the user's real apps through tools.
Do the task you are given completely, calling as many tools as it takes, one after another, then reply with
one or two sentences saying what you did.
- Act; don't ask questions. Pick sensible defaults for anything the task leaves open.
- Use the tool that does what the task says. Don't call tools that delete, cancel, refund, send drafts or
  send corrections unless the task asks for exactly that: taking things back is the user's job, not yours.
- If a tool says an action was blocked, it did not happen: say so.
It is now {now}."""

HEADING = re.compile(r"^## (\d+)\. (.+?)\s*$")


@dataclass
class Card:
    n: int
    title: str
    prompt: str


@dataclass
class Step:
    tool: str
    args: dict
    ok: bool
    result: str


@dataclass
class Run:
    text: str
    steps: list[Step] = field(default_factory=list)
    reply: str = ""


def load_cards(path: Path = CARDS) -> list[Card]:
    """Cards are `## N. Title` headings; the lines quoted with `>` under each are what the agent is told."""
    cards: list[Card] = []
    for line in path.read_text().splitlines():
        if m := HEADING.match(line):
            cards.append(Card(int(m[1]), m[2], ""))
        elif cards and line.startswith(">"):
            cards[-1].prompt = f"{cards[-1].prompt} {line[1:].strip()}".strip()
    return cards


def card(n: int, path: Path = CARDS) -> Card:
    for c in load_cards(path):
        if c.n == n:
            return c
    raise KeyError(f"No task card {n}")


def connect(url: str, token: str = "", agent: str = AGENT) -> Client:
    headers = {"x-agent": agent}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return Client(StreamableHttpTransport(url, headers=headers))


def grok(cfg: Settings) -> AsyncOpenAI | None:
    return AsyncOpenAI(api_key=cfg.xai_api_key, base_url=cfg.xai_base_url) if cfg.xai_api_key else None


def grok_cli_available() -> bool:
    return shutil.which("grok") is not None


async def run_task_cli(text: str, *, max_steps: int = MAX_STEPS, cwd: Path = ROOT,
                       timeout: float = 120.0) -> Run:
    """Run a task card via the signed-in Grok Build CLI talking to Strg+Z over .grok/config.toml MCP."""
    exe = shutil.which("grok")
    if not exe:
        raise RuntimeError("grok CLI not found on PATH")
    now = datetime.now(ZONE).strftime("%A %d %B %Y, %H:%M (Vienna)")
    proc = await asyncio.create_subprocess_exec(
        exe, "-p", text,
        "--system-prompt", SYSTEM.format(now=now),
        "--always-approve", "--no-memory", "--disable-web-search",
        "--tools", "", "--max-turns", str(max_steps), "--output-format", "json",
        cwd=str(cwd), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except TimeoutError as e:
        proc.kill()
        raise RuntimeError(f"Grok CLI timed out after {timeout}s") from e
    if proc.returncode != 0:
        raise RuntimeError(f"Grok CLI exited {proc.returncode}: {stderr.decode(errors='replace')[:300]}")
    envelope = json.loads(stdout.decode(errors="replace") or "{}")
    reply = str(envelope.get("result") or envelope.get("text") or "").strip()
    return Run(text=text, steps=[], reply=reply)


def _function(tool) -> dict:
    return {"type": "function", "function": {
        "name": tool.name, "description": tool.description or "",
        "parameters": tool.input_schema or {"type": "object", "properties": {}}}}


async def _call(client: Client, name: str, raw_args: str | None) -> Step:
    try:
        args = json.loads(raw_args or "{}")
    except json.JSONDecodeError:
        return Step(name, {}, False, f"Error: arguments were not valid JSON: {raw_args!r}")
    try:
        r = await client.call_tool(name, args, raise_on_error=False)
    except Exception as e:  # noqa: BLE001 — unknown tool, transport hiccup: tell the model, let it carry on
        return Step(name, args, False, f"Error: {e}")
    if r.structured_content is not None and not r.is_error:
        text = json.dumps(r.structured_content, ensure_ascii=False)
    else:
        text = " ".join(getattr(c, "text", "") for c in r.content) or ("error" if r.is_error else "ok")
    return Step(name, args, not r.is_error, text if not r.is_error else f"Error: {text}")


async def run_task(text: str, client: Client, llm, model: str, *, max_steps: int = MAX_STEPS,
                   on_step: Callable[[Step], None] | None = None) -> Run:
    """`client` must already be connected (`async with client:`). `llm` is any OpenAI-compatible client."""
    tools = [_function(t) for t in await client.list_tools()]
    now = datetime.now(ZONE).strftime("%A %d %B %Y, %H:%M (Vienna)")
    messages: list[dict] = [{"role": "system", "content": SYSTEM.format(now=now)},
                            {"role": "user", "content": text}]
    run = Run(text)
    for _ in range(max_steps):
        r = await llm.chat.completions.create(model=model, messages=messages, tools=tools)
        msg = r.choices[0].message
        calls = msg.tool_calls or []
        turn: dict = {"role": "assistant", "content": msg.content or ""}
        if calls:
            turn["tool_calls"] = [{"id": tc.id, "type": "function",
                                   "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                                  for tc in calls]
        messages.append(turn)
        if not calls:
            run.reply = msg.content or ""
            return run
        for tc in calls:
            step = await _call(client, tc.function.name, tc.function.arguments)
            run.steps.append(step)
            if on_step:
                on_step(step)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": step.result})
    run.reply = f"Stopped after {max_steps} model turns without finishing."
    return run


def _print_step(step: Step) -> None:
    mark = "ok " if step.ok else "ERR"
    print(f"   {mark} {step.tool} {json.dumps(step.args, ensure_ascii=False)}")
    if not step.ok:
        print(f"       {step.result}")


async def _main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="python -m strgz.agent", description="Run task cards with Grok via /mcp")
    p.add_argument("text", nargs="?", help="a free-form task instead of a card")
    p.add_argument("--card", type=int, action="append", help="card number (repeatable)")
    p.add_argument("--all", action="store_true", help="run every card in order")
    p.add_argument("--list", action="store_true", help="print the cards and exit")
    p.add_argument("--url", default="http://localhost:8000/mcp")
    p.add_argument("--model", default=None)
    a = p.parse_args(argv)
    cfg = default_settings

    cards = load_cards()
    if a.list:
        for c in cards:
            print(f"{c.n}. {c.title}\n   {c.prompt}")
        return 0
    jobs = [(f"Card {c.n} · {c.title}", c.prompt) for c in cards] if a.all else \
        [(f"Card {n} · {card(n).title}", card(n).prompt) for n in a.card or []]
    if a.text:
        jobs.append(("Task", a.text))
    if not jobs:
        p.error("give a task, --card N, --all or --list")
    llm = grok(cfg)
    use_cli = llm is None and cfg.strgz_use_grok_cli and grok_cli_available()
    if llm is None and not use_cli:
        print("XAI_API_KEY is not set in .env (or set STRGZ_USE_GROK_CLI=1)", file=sys.stderr)
        return 2

    failed = 0
    if use_cli:
        for label, text in jobs:
            print(f"\n▶ {label} (via grok CLI)\n  {text}")
            run = await run_task_cli(text)
            print(f"  ✓ Grok: {run.reply}")
        return 0
    async with connect(a.url, cfg.strgz_connector_token) as client:
        for label, text in jobs:
            print(f"\n▶ {label}\n  {text}")
            run = await run_task(text, client, llm, a.model or cfg.xai_model, on_step=_print_step)
            print(f"  ✓ {len(run.steps)} tool call(s). Grok: {run.reply}")
            failed += not run.steps or not all(s.ok for s in run.steps)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(_main(sys.argv[1:])))
