"""Gmail API v1 wrapper: hold-as-draft, then send; undo is delete draft or send a correction."""

import base64
from email.mime.text import MIMEText

from fastmcp import FastMCP
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..config import settings
from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("gmail")
READS = {"get_draft"}


def configured() -> bool:
    return settings.path(settings.google_token).exists()


def _service():
    creds = Credentials.from_authorized_user_file(str(settings.path(settings.google_token)))
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _raw_message(to: str, subject: str, body: str) -> str:
    msg = MIMEText(body)
    msg["to"] = to
    msg["subject"] = subject
    return base64.urlsafe_b64encode(msg.as_bytes()).decode()


def _header(payload: dict, name: str) -> str | None:
    name_l = name.lower()
    for h in payload.get("headers") or []:
        if h.get("name", "").lower() == name_l:
            return h.get("value")
    return None


@mcp.tool
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email (held as a Gmail Draft until the hold ends)."""
    raw = _raw_message(to, subject, body)
    draft = _service().users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
    return {"draft_id": draft["id"], "to": to, "subject": subject, "body": body}


@mcp.tool
def send_email_now(to: str, subject: str, body: str) -> dict:
    """Send an email immediately (irreversible; asks a human first)."""
    raw = _raw_message(to, subject, body)
    sent = _service().users().messages().send(userId="me", body={"raw": raw}).execute()
    return {"message_id": sent["id"], "to": to, "subject": subject}


@mcp.tool
def delete_draft(draft_id: str) -> dict:
    """Delete a draft permanently."""
    try:
        _service().users().drafts().delete(userId="me", id=draft_id).execute()
    except HttpError as e:
        if e.resp.status not in (404, 410):
            raise
    return {"deleted": draft_id}


@mcp.tool
def send_draft(draft_id: str) -> dict:
    """Really send a held draft."""
    sent = _service().users().drafts().send(userId="me", body={"id": draft_id}).execute()
    return {"message_id": sent["id"]}


@mcp.tool
def send_correction(to: str, subject: str, message_id: str) -> dict:
    """Trash the sent copy and send a short correction."""
    svc = _service()
    try:
        svc.users().messages().trash(userId="me", id=message_id).execute()
    except HttpError as e:
        if e.resp.status not in (404, 410):
            raise
    raw = _raw_message(to, f"Correction: {subject}", "Please disregard my previous email.")
    sent = svc.users().messages().send(userId="me", body={"raw": raw}).execute()
    return {"correction_id": sent["id"], "trashed": message_id}


@mcp.tool
def get_draft(draft_id: str) -> dict:
    """Read a draft (stable fields only)."""
    try:
        draft = _service().users().drafts().get(userId="me", id=draft_id, format="full").execute()
    except HttpError as e:
        if e.resp.status in (404, 410):
            return ABSENT
        raise
    payload = (draft.get("message") or {}).get("payload") or {}
    subject = _header(payload, "Subject") or ""
    return {"exists": True, "subject": subject}


# --- undo plans -----------------------------------------------------------------------------------


def _send_email(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Email {r['to']}: {r['subject']}",
        colour="green",
        undo=Call("delete_draft", {"draft_id": r["draft_id"]}),
        undo_label="Delete the held draft",
        read=Call("get_draft", {"draft_id": r["draft_id"]}),
        expect=ABSENT,
        note="Held in Gmail Drafts until hold ends",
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
        undo_label="Trash own copy and send a correction",
        compensating=True,
        note="Sent. Recipient keeps original; undo trashes your copy and sends a short correction",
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
