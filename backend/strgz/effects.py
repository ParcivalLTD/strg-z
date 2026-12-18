"""How a service wrapper tells the proxy what its actions did and how to take them back.

A wrapper module exposes:
    mcp       FastMCP server with its tools (forward, undo and read tools)
    EFFECTS   {tool_name: EffectSpec} for every tool that changes the world
    READS     {tool_name, ...} for read-only tools (pass through, never logged)
    configured() -> bool   whether its credentials are present

Tool names inside a wrapper are local ("delete_event"); the proxy adds the namespace ("calendar_").

Read tools must return a *normalised* dict: only stable fields, no timestamps that change on their own,
and {"exists": False} when the object is gone. Undo verification and the conflict check compare these
dicts for equality, so anything volatile in them makes every undo look like a failure.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

Colour = Literal["green", "amber", "red"]
ABSENT: dict = {"exists": False}


@dataclass
class Call:
    tool: str
    args: dict = field(default_factory=dict)

    def qualified(self, namespace: str) -> dict:
        return {"tool": f"{namespace}_{self.tool}", "args": self.args}


@dataclass
class UndoPlan:
    title: str
    colour: Colour
    undo: Call | None = None
    undo_label: str = ""
    read: Call | None = None  # re-reads the affected object
    expect: dict | None = None  # what `read` returns once undone; None = the read_before snapshot
    note: str | None = None
    hold: bool = False  # hold, don't send: release after the configured hold
    release: Call | None = None  # what runs when the hold ends
    compensating: bool = False  # undo is a correction, not a true undo (red)


@dataclass
class EffectSpec:
    plan: Callable[[dict, dict, dict | None], UndoPlan]  # (args, result, before) -> plan
    title: Callable[[dict], str] | None = None  # summary before the call runs (for "pending" rows)
    read_before: Callable[[dict], Call] | None = None  # snapshot taken before the action (updates)
    on_release: Callable[[dict, dict, dict], UndoPlan] | None = None  # (args, result, release_result)
    confirm: bool = False  # red with no hold: a human must say yes first


class Registry:
    def __init__(self) -> None:
        self.effects: dict[str, tuple[str, EffectSpec]] = {}
        self.reads: set[str] = set()

    def add(self, namespace: str, effects: dict[str, EffectSpec], reads: set[str]) -> None:
        for name, spec in effects.items():
            self.effects[f"{namespace}_{name}"] = (namespace, spec)
        self.reads |= {f"{namespace}_{name}" for name in reads}

    def get(self, tool: str) -> tuple[str, EffectSpec] | None:
        return self.effects.get(tool)

    def is_read(self, tool: str) -> bool:
        return tool in self.reads
