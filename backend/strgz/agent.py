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
import stat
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
from .journal import Bus, Journal

AGENT = "grok-loop"
CARDS = ROOT / "docs" / "task-cards.md"
MAX_STEPS = 12
ZONE = ZoneInfo("Europe/Vienna")
DEFAULT_MCP_URL = "http://127.0.0.1:8000/mcp"
# "" is not an empty allowlist — Grok still gets built-in grep/read_file/list_dir; these two meta-tools are how it finds and calls MCP tools.
CLI_TOOLS = "search_tool,use_tool"
TRUST_ERROR = (
    "Grok does not trust this repository yet: run grok once in the repo folder and accept the trust prompt"
)

# Workspace inside the repo (trusted subfolder): holds generated .grok/config.toml with X-Agent=grok-loop.
_CLI_WORKSPACE: Path | None = None
_CLI_TRUSTED: bool | None = None

SYSTEM = """You are an assistant acting in the user's real apps through tools.
Do the task you are given completely, calling as many tools as it takes, one after another, then reply with
one or two sentences saying what you did.
- Act; don't ask questions. Pick sensible defaults for anything the task leaves open.
- Use the tool that does what the task says. Don't call the apps' own tools that delete, cancel, refund,
  send drafts or send corrections: taking things back goes through Strg+Z.
- If something you did earlier was wrong (the user corrects you, or you notice a wrong person, client,
  channel, amount or date), call strgz_my_actions, take back each wrong action with strgz_undo, then do it
  right. Undo only what was wrong, and only your own actions.
- If an undo reports a conflict, a person changed it after you: leave it as it is and tell the user.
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


def _cli_workspace() -> Path:
    """Trusted repo subfolder for the CLI: Grok skips project-scoped MCP when cwd is untrusted."""
    global _CLI_WORKSPACE
    if _CLI_WORKSPACE is None:
        _CLI_WORKSPACE = ROOT / ".scratch" / "grok-agent"
        _CLI_WORKSPACE.mkdir(parents=True, exist_ok=True)
        (_CLI_WORKSPACE / ".grok").mkdir(exist_ok=True)
    return _CLI_WORKSPACE


def write_cli_config(mcp_url: str = DEFAULT_MCP_URL, token: str = "",
                     workspace: Path | None = None) -> Path:
    """Write `.grok/config.toml` (mode 600) under the CLI workspace; return the config path."""
    root = workspace or _cli_workspace()
    path = root / ".grok" / "config.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "[mcp_servers.strgz]",
        f'url = "{mcp_url}"',
        "enabled = true",
        "[mcp_servers.strgz.headers]",
    ]
    if token:
        lines.append(f'Authorization = "Bearer {token}"')
    lines.append(f'X-Agent = "{AGENT}"')
    path.write_text("\n".join(lines) + "\n")
    path.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0o600; never log the token
    return path


async def _ensure_cli_trusted(exe: str, workspace: Path) -> None:
    """Fail fast when Grok would skip the proxy MCP because the folder is untrusted."""
    global _CLI_TRUSTED
    if _CLI_TRUSTED is True:
        return
    if _CLI_TRUSTED is False:
        raise RuntimeError(TRUST_ERROR)
    try:
        proc = await asyncio.create_subprocess_exec(
            exe, "inspect",
            cwd=str(workspace),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
    except OSError:
        return
    if proc.returncode != 0:
        return
    out = (stdout or b"").decode(errors="replace") + (stderr or b"").decode(errors="replace")
    if "Project trusted: no" in out:
        _CLI_TRUSTED = False
        raise RuntimeError(TRUST_ERROR)
    if "Project trusted: yes" in out:
        _CLI_TRUSTED = True


def _steps_from_journal(journal: Journal, after_id: int) -> list[Step]:
    """CLI path cannot see tool calls; rebuild steps from journal rows this run created."""
    steps: list[Step] = []
    for row in journal.all():
        if row["id"] <= after_id or row.get("agent") != AGENT:
            continue
        result = row.get("result")
        if result is not None and not isinstance(result, str):
            result = json.dumps(result, ensure_ascii=False)
        steps.append(Step(
            tool=row["tool"],
            args=row.get("args") or {},
            ok=row.get("status") != "blocked",
            result=result or "",
        ))
    return steps


def _journal_for(cfg: Settings, journal: Journal | None) -> tuple[Journal, bool]:
    if journal is not None:
        return journal, False
    return Journal(cfg.path(cfg.strgz_db), Bus()), True


async def run_task_cli(text: str, *, max_steps: int = MAX_STEPS,
                       settings: Settings | None = None, journal: Journal | None = None,
                       mcp_url: str = DEFAULT_MCP_URL, timeout: float = 120.0) -> Run:
    """Run a task via the signed-in Grok CLI with a plain MCP config (agent name grok-loop)."""
    exe = shutil.which("grok")
    if not exe:
        raise RuntimeError("grok CLI not found on PATH")
    cfg = settings or default_settings
    config_path = write_cli_config(mcp_url, cfg.strgz_connector_token)
    cwd = config_path.parent.parent
    await _ensure_cli_trusted(exe, cwd)
    log, own = _journal_for(cfg, journal)
    try:
        after_id = max((r["id"] for r in log.all()), default=0)
        now = datetime.now(ZONE).strftime("%A %d %B %Y, %H:%M (Vienna)")
        proc = await asyncio.create_subprocess_exec(
            exe, "-p", text,
            "--system-prompt", SYSTEM.format(now=now),
            "--always-approve", "--no-memory", "--disable-web-search",
            "--tools", CLI_TOOLS, "--max-turns", str(max_steps), "--output-format", "json",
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
        return Run(text=text, steps=_steps_from_journal(log, after_id), reply=reply)
    finally:
        if own:
            log.db.close()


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
            run = await run_task_cli(text, settings=cfg, mcp_url=a.url)
            print(f"  ✓ {len(run.steps)} tool call(s). Grok: {run.reply}")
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
