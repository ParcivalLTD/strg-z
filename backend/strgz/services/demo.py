"""In-memory demo world: calendar, chat, payments and email with no credentials.

Lets the whole loop (agent → proxy → journal → UI → rewind) run before any real token is wired,
and is the template for the real wrappers: same tool shapes, same EFFECTS/READS contract.
"""

import itertools
from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP

from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("demo")
READS = {"get_event", "get_message", "get_payment", "get_draft", "get_sent"}

_ids = itertools.count(1)
WORLD: dict[str, dict] = {"events": {}, "messages": {}, "payments": {}, "drafts": {}, "sent": {}}
# Wired by the server so GET /api/demo/world and the world SSE event stay in sync with mutations
# (including undos that call tools with middleware off).
_on_change: Callable[[], None] | None = None


def on_change(cb: Callable[[], None] | None) -> None:
    global _on_change
    _on_change = cb


def snapshot() -> dict[str, Any]:
    """Public demo-world state for the second-screen grid."""
    return {
        "events": [dict(v) for v in WORLD["events"].values()],
        "messages": [dict(v) for v in WORLD["messages"].values()],
        "payments": [dict(v) for v in WORLD["payments"].values()],
        "drafts": [dict(v) for v in WORLD["drafts"].values()],
        "sent": [dict(v) for v in WORLD["sent"].values()],
    }


def _notify() -> None:
    if _on_change is not None:
        _on_change()


def reset() -> None:
    for v in WORLD.values():
        v.clear()
    _notify()


def configured() -> bool:
    return True


def _id(prefix: str) -> str:
    return f"{prefix}_{next(_ids)}"


# --- calendar ---------------------------------------------------------------------------------

@mcp.tool
def create_event(title: str, when: str, guests: list[str] | None = None) -> dict:
    """Create a calendar event. Guests get an invite."""
    ev = {"id": _id("ev"), "title": title, "when": when, "guests": guests or []}
    WORLD["events"][ev["id"]] = ev
    _notify()
    return ev


@mcp.tool
def rename_event(event_id: str, title: str) -> dict:
    """Rename an existing calendar event."""
    WORLD["events"][event_id]["title"] = title
    _notify()
    return WORLD["events"][event_id]


@mcp.tool
def delete_event(event_id: str, notify: bool = False) -> dict:
    """Delete a calendar event."""
    WORLD["events"].pop(event_id, None)
    _notify()
    return {"deleted": event_id, "notified": notify}


@mcp.tool
def get_event(event_id: str) -> dict:
    """Read a calendar event."""
    ev = WORLD["events"].get(event_id)
    return {"exists": True, "title": ev["title"], "when": ev["when"]} if ev else ABSENT


def person_edits_event(event_id: str, title: str) -> None:
    """A human edits the event directly, outside the agent (drives the conflict check)."""
    WORLD["events"][event_id]["title"] = title
    _notify()


# --- chat -------------------------------------------------------------------------------------

@mcp.tool
def post_message(channel: str, text: str) -> dict:
    """Post a chat message as the bot."""
    msg = {"ts": _id("msg"), "channel": channel, "text": text}
    WORLD["messages"][msg["ts"]] = msg
    _notify()
    return msg


@mcp.tool
def delete_message(ts: str) -> dict:
    """Delete one of the bot's messages."""
    WORLD["messages"].pop(ts, None)
    _notify()
    return {"deleted": ts}


@mcp.tool
def get_message(ts: str) -> dict:
    """Read a chat message."""
    m = WORLD["messages"].get(ts)
    return {"exists": True, "text": m["text"]} if m else ABSENT


# --- payments (authorise, don't charge) -----------------------------------------------------------

@mcp.tool
def charge(amount_eur: float, customer: str) -> dict:
    """Charge a customer. Authorised now, captured later."""
    p = {"payment_id": _id("pi"), "amount_eur": amount_eur, "customer": customer, "status": "requires_capture"}
    WORLD["payments"][p["payment_id"]] = p
    _notify()
    return p


@mcp.tool
def cancel_payment(payment_id: str) -> dict:
    """Cancel an authorised payment; the hold on the card is released."""
    WORLD["payments"][payment_id]["status"] = "canceled"
    _notify()
    return {"payment_id": payment_id, "status": "canceled"}


@mcp.tool
def get_payment(payment_id: str) -> dict:
    """Read a payment."""
    p = WORLD["payments"].get(payment_id)
    return {"exists": True, "status": p["status"], "amount_eur": p["amount_eur"]} if p else ABSENT


# --- email (hold, don't send) -------------------------------------------------------------------

@mcp.tool
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email."""
    d = {"draft_id": _id("draft"), "to": to, "subject": subject, "body": body}
    WORLD["drafts"][d["draft_id"]] = d
    _notify()
    return d


@mcp.tool
def delete_draft(draft_id: str) -> dict:
    """Delete a draft permanently."""
    WORLD["drafts"].pop(draft_id, None)
    _notify()
    return {"deleted": draft_id}


@mcp.tool
def get_draft(draft_id: str) -> dict:
    """Read a draft."""
    d = WORLD["drafts"].get(draft_id)
    return {"exists": True, "subject": d["subject"]} if d else ABSENT


@mcp.tool
def send_draft(draft_id: str) -> dict:
    """Really send a held draft."""
    d = WORLD["drafts"].pop(draft_id)
    mid = _id("mail")
    WORLD["sent"][mid] = {**d, "message_id": mid}
    _notify()
    return {"message_id": mid}


@mcp.tool
def send_correction(message_id: str) -> dict:
    """Send a short correction for an email that already went out."""
    orig = WORLD["sent"][message_id]
    cid = _id("mail")
    WORLD["sent"][cid] = {"to": orig["to"], "subject": f"Correction: {orig['subject']}",
                          "body": "Please disregard my previous email.", "message_id": cid}
    _notify()
    return {"correction_id": cid}


@mcp.tool
def get_sent(message_id: str) -> dict:
    """Read a sent email."""
    m = WORLD["sent"].get(message_id)
    return {"exists": True, "subject": m["subject"]} if m else ABSENT


# --- undo plans -----------------------------------------------------------------------------------

def _create_event(a: dict, r: dict, _b) -> UndoPlan:
    guests = bool(r["guests"])
    return UndoPlan(
        title=f"{r['title']} · {r['when']}" + (f" · {', '.join(r['guests'])}" if guests else ""),
        colour="amber" if guests else "green",
        undo=Call("delete_event", {"event_id": r["id"], "notify": guests}),
        undo_label="Delete event, notify guests" if guests else "Delete event, no notifications",
        read=Call("get_event", {"event_id": r["id"]}),
        expect=ABSENT,
        note="Guests already got the invite; they will get a cancellation" if guests else None,
    )


def _rename_event(a: dict, r: dict, before: dict) -> UndoPlan:
    return UndoPlan(
        title=f"Rename event to “{a['title']}”",
        colour="green",
        undo=Call("rename_event", {"event_id": a["event_id"], "title": before["title"]}),
        undo_label=f"Rename back to “{before['title']}”",
        read=Call("get_event", {"event_id": a["event_id"]}),
    )


def _post_message(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Post in {r['channel']}: {r['text']}",
        colour="green",
        undo=Call("delete_message", {"ts": r["ts"]}),
        undo_label="Delete message",
        read=Call("get_message", {"ts": r["ts"]}),
        expect=ABSENT,
    )


def _charge(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Charge {r['customer']} €{r['amount_eur']:.2f}",
        colour="green",
        undo=Call("cancel_payment", {"payment_id": r["payment_id"]}),
        undo_label="Cancel payment, release the hold",
        read=Call("get_payment", {"payment_id": r["payment_id"]}),
        expect={"exists": True, "status": "canceled", "amount_eur": r["amount_eur"]},
        note="Authorised, not captured",
    )


def _send_email(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Email {r['to']}: {r['subject']}",
        colour="green",
        undo=Call("delete_draft", {"draft_id": r["draft_id"]}),
        undo_label="Delete the held draft",
        read=Call("get_draft", {"draft_id": r["draft_id"]}),
        expect=ABSENT,
        note="Held in Drafts until the hold ends",
        hold=True,
        release=Call("send_draft", {"draft_id": r["draft_id"]}),
    )


def _email_sent(a: dict, r: dict, released: dict) -> UndoPlan:
    return UndoPlan(
        title=f"Email {r['to']}: {r['subject']}",
        colour="red",
        undo=Call("send_correction", {"message_id": released["message_id"]}),
        undo_label="Send a correction",
        compensating=True,
        note="Sent. The recipient keeps the original; undo sends a correction",
    )


EFFECTS = {
    "create_event": EffectSpec(plan=_create_event),
    "rename_event": EffectSpec(plan=_rename_event,
                               read_before=lambda a: Call("get_event", {"event_id": a["event_id"]})),
    "post_message": EffectSpec(plan=_post_message),
    "charge": EffectSpec(plan=_charge),
    "send_email": EffectSpec(plan=_send_email, on_release=_email_sent),
}
# Undo-side tools (delete_event, send_draft, ...) are deliberately in neither EFFECTS nor READS: the engine
# calls them without middleware, and if an agent calls one directly it is logged as honest red.
