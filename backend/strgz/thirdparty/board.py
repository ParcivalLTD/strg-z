"""A project board (Trello-like, in memory) that nobody wrote an undo for.

It stands in for any third-party MCP server: plain tools, no EFFECTS, no READS. The proxy has never
seen it, so every world-changing call is handed to Grok (`strgz/infer.py`) to work out the undo.
Read tools carry `readOnlyHint`, as a well-behaved MCP server declares them; that is the only thing
the proxy trusts about it.
"""

import itertools
from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP

mcp = FastMCP("board")
READ_ONLY = {"readOnlyHint": True}
COLUMNS = ("To do", "Doing", "Done")

_ids = itertools.count(1)
CARDS: dict[str, dict] = {}
# Wired by the server so GET /api/board and the board SSE event stay in sync with mutations
# (including undos that call tools with middleware off).
_on_change: Callable[[dict[str, Any]], None] | None = None


def on_change(cb: Callable[[dict[str, Any]], None] | None) -> None:
    global _on_change
    _on_change = cb


def snapshot() -> dict[str, Any]:
    """Public board state for the UI: columns plus non-archived cards."""
    cards = [
        {"card_id": c["card_id"], "title": c["title"], "column": c["column"]}
        for c in CARDS.values()
        if not c["archived"]
    ]
    return {"columns": list(COLUMNS), "cards": cards}


def _notify() -> None:
    if _on_change is not None:
        _on_change(snapshot())


def reset() -> None:
    CARDS.clear()
    _notify()


def _card(card_id: str) -> dict:
    if card_id not in CARDS:
        raise ValueError(f"No card {card_id}")
    return CARDS[card_id]


def _column(column: str) -> str:
    if column not in COLUMNS:
        raise ValueError(f"column must be one of {list(COLUMNS)}")
    return column


@mcp.tool
def create_card(title: str, column: str = "To do") -> dict:
    """Add a card to the project board."""
    card = {"card_id": f"card_{next(_ids)}", "title": title, "column": _column(column), "archived": False}
    CARDS[card["card_id"]] = card
    _notify()
    return dict(card)


@mcp.tool
def move_card(card_id: str, column: str) -> dict:
    """Move a card to another column (To do, Doing, Done)."""
    _card(card_id)["column"] = _column(column)
    _notify()
    return dict(CARDS[card_id])


@mcp.tool
def rename_card(card_id: str, title: str) -> dict:
    """Change a card's title."""
    _card(card_id)["title"] = title
    _notify()
    return dict(CARDS[card_id])


@mcp.tool
def archive_card(card_id: str) -> dict:
    """Archive a card: it disappears from the board but can be restored."""
    _card(card_id)["archived"] = True
    _notify()
    return dict(CARDS[card_id])


@mcp.tool
def restore_card(card_id: str) -> dict:
    """Bring an archived card back onto the board."""
    _card(card_id)["archived"] = False
    _notify()
    return dict(CARDS[card_id])


@mcp.tool
def delete_card(card_id: str) -> dict:
    """Delete a card for good."""
    CARDS.pop(card_id, None)
    _notify()
    return {"deleted": card_id}


@mcp.tool(annotations=READ_ONLY)
def list_cards(column: str | None = None) -> dict:
    """List the cards on the board (not archived), optionally in one column."""
    cards = [c for c in CARDS.values() if not c["archived"] and (column is None or c["column"] == column)]
    return {"cards": [{"card_id": c["card_id"], "title": c["title"], "column": c["column"]} for c in cards]}


@mcp.tool(annotations=READ_ONLY)
def get_card(card_id: str) -> dict:
    """Read one card, including archived ones."""
    c = CARDS.get(card_id)
    if c is None:
        return {"exists": False}
    return {"exists": True, "title": c["title"], "column": c["column"], "archived": c["archived"]}
