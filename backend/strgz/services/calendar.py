"""Google Calendar API v3 wrapper: create / update / delete with verified undo."""

from fastmcp import FastMCP
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..config import settings
from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("calendar")
READS = {"get_event"}


def configured() -> bool:
    return settings.path(settings.google_token).exists()


def _service():
    creds = Credentials.from_authorized_user_file(str(settings.path(settings.google_token)))
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


def _cal_id() -> str:
    return settings.google_calendar_id


def _when(field: dict | None) -> str | None:
    if not field:
        return None
    return field.get("dateTime") or field.get("date")


def _normalise(ev: dict) -> dict:
    return {
        "exists": True,
        "title": ev.get("summary") or "",
        "start": _when(ev.get("start")),
        "end": _when(ev.get("end")),
    }


def _body(title: str | None, start_iso: str | None, end_iso: str | None, guests: list[str] | None = None) -> dict:
    body: dict = {}
    if title is not None:
        body["summary"] = title
    if start_iso is not None:
        body["start"] = {"dateTime": start_iso}
    if end_iso is not None:
        body["end"] = {"dateTime": end_iso}
    if guests is not None:
        body["attendees"] = [{"email": g} for g in guests]
    return body


@mcp.tool
def create_event(
    title: str, start_iso: str, end_iso: str, guests: list[str] | None = None
) -> dict:
    """Create a calendar event. Guests get an invite."""
    guests = guests or []
    body = _body(title, start_iso, end_iso, guests)
    send = "all" if guests else "none"
    ev = _service().events().insert(calendarId=_cal_id(), body=body, sendUpdates=send).execute()
    return {
        "event_id": ev["id"],
        "title": title,
        "start": start_iso,
        "end": end_iso,
        "guests": guests,
    }


@mcp.tool
def update_event(
    event_id: str,
    title: str | None = None,
    start_iso: str | None = None,
    end_iso: str | None = None,
) -> dict:
    """Update an existing calendar event's title and/or times."""
    body = _body(title, start_iso, end_iso)
    ev = _service().events().patch(calendarId=_cal_id(), eventId=event_id, body=body).execute()
    return {"event_id": event_id, **_normalise(ev)}


@mcp.tool
def delete_event(event_id: str, send_updates: str = "none") -> dict:
    """Delete a calendar event."""
    try:
        _service().events().delete(
            calendarId=_cal_id(), eventId=event_id, sendUpdates=send_updates
        ).execute()
    except HttpError as e:
        if e.resp.status not in (404, 410):
            raise
    return {"deleted": event_id, "send_updates": send_updates}


@mcp.tool
def get_event(event_id: str) -> dict:
    """Read a calendar event (stable fields only)."""
    try:
        ev = _service().events().get(calendarId=_cal_id(), eventId=event_id).execute()
    except HttpError as e:
        if e.resp.status in (404, 410):
            return ABSENT
        raise
    if ev.get("status") == "cancelled":
        return ABSENT
    return _normalise(ev)


# --- undo plans -----------------------------------------------------------------------------------


def _create_event(a: dict, r: dict, _b) -> UndoPlan:
    guests = bool(r.get("guests"))
    return UndoPlan(
        title=f"{r['title']} · {r['start']}" + (f" · {', '.join(r['guests'])}" if guests else ""),
        colour="amber" if guests else "green",
        undo=Call("delete_event", {"event_id": r["event_id"], "send_updates": "all" if guests else "none"}),
        undo_label="Delete event, notify guests" if guests else "Delete event, no notifications",
        read=Call("get_event", {"event_id": r["event_id"]}),
        expect=ABSENT,
        note="Guests already got the invite; they will get a cancellation" if guests else None,
    )


def _update_event(a: dict, r: dict, before: dict) -> UndoPlan:
    return UndoPlan(
        title=f"Update event “{before.get('title') or a['event_id']}”",
        colour="green",
        undo=Call(
            "update_event",
            {
                "event_id": a["event_id"],
                "title": before.get("title"),
                "start_iso": before.get("start"),
                "end_iso": before.get("end"),
            },
        ),
        undo_label=f"Restore “{before.get('title')}”",
        read=Call("get_event", {"event_id": a["event_id"]}),
    )


EFFECTS = {
    "create_event": EffectSpec(plan=_create_event),
    "update_event": EffectSpec(
        plan=_update_event,
        read_before=lambda a: Call("get_event", {"event_id": a["event_id"]}),
    ),
}
