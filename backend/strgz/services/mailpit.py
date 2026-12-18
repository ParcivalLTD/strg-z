"""Local Mailpit SMTP + REST email wrapper with the same Draft-hold → Sent-red lifecycle as Gmail.

Active only when Mailpit is configured and Gmail is not, so the two don't duplicate email tools.
"""

import itertools
import smtplib
from email.mime.text import MIMEText

from fastmcp import FastMCP

from ..config import settings
from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("mailpit")
READS = {"get_draft"}

_ids = itertools.count(1)
DRAFTS: dict[str, dict] = {}
SENT: dict[str, dict] = {}


def reset() -> None:
    DRAFTS.clear()
    SENT.clear()


def configured() -> bool:
    if not settings.mailpit_api_url:
        return False
    # Prefer real Gmail when Google OAuth is present; Mailpit is the local fallback.
    return not settings.path(settings.google_token).exists()


def _id(prefix: str) -> str:
    return f"{prefix}_{next(_ids)}"


def _smtp_send(to: str, subject: str, body: str) -> str:
    msg = MIMEText(body)
    msg["To"] = to
    msg["From"] = "strgz@localhost"
    msg["Subject"] = subject
    mid = _id("mail")
    msg["Message-ID"] = f"<{mid}@strgz.local>"
    with smtplib.SMTP(settings.mailpit_smtp_host, settings.mailpit_smtp_port, timeout=10) as s:
        s.send_message(msg)
    SENT[mid] = {"message_id": mid, "to": to, "subject": subject, "body": body}
    return mid


@mcp.tool
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email (held as a local draft until the hold ends)."""
    draft_id = _id("draft")
    DRAFTS[draft_id] = {"draft_id": draft_id, "to": to, "subject": subject, "body": body}
    return {"draft_id": draft_id, "to": to, "subject": subject, "body": body}


@mcp.tool
def send_email_now(to: str, subject: str, body: str) -> dict:
    """Send an email immediately via SMTP (irreversible; asks a human first)."""
    mid = _smtp_send(to, subject, body)
    return {"message_id": mid, "to": to, "subject": subject}


@mcp.tool
def delete_draft(draft_id: str) -> dict:
    """Delete a held draft permanently."""
    DRAFTS.pop(draft_id, None)
    return {"deleted": draft_id}


@mcp.tool
def send_draft(draft_id: str) -> dict:
    """Really send a held draft via SMTP into Mailpit."""
    d = DRAFTS.pop(draft_id)
    mid = _smtp_send(d["to"], d["subject"], d["body"])
    return {"message_id": mid}


@mcp.tool
def send_correction(to: str, subject: str, message_id: str = "") -> dict:
    """Send a short correction email into Mailpit (recipient keeps the original)."""
    cid = _smtp_send(to, f"Correction: {subject}", "Please disregard my previous email.")
    return {"correction_id": cid, "original_id": message_id}


@mcp.tool
def get_draft(draft_id: str) -> dict:
    """Read a held draft (stable fields only)."""
    d = DRAFTS.get(draft_id)
    return {"exists": True, "subject": d["subject"]} if d else ABSENT


# --- undo plans -----------------------------------------------------------------------------------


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
        undo=Call(
            "send_correction",
            {"to": r["to"], "subject": r["subject"], "message_id": released["message_id"]},
        ),
        undo_label="Send a correction",
        compensating=True,
        note="Sent. Recipient keeps original; undo sends a short correction",
    )


def _send_email_now(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Email {r['to']}: {r['subject']} (now)",
        colour="red",
        note="Sent immediately. Can't be taken back.",
    )


EFFECTS = {
    "send_email": EffectSpec(plan=_send_email, on_release=_email_sent),
    "send_email_now": EffectSpec(
        plan=_send_email_now,
        title=lambda a: f"Email {a['to']}: {a['subject']} (now)",
        confirm=True,
    ),
}
