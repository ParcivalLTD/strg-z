"""Verification gate for calendar / gmail / mailpit wrappers (mocked Google + SMTP)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from strgz.config import Settings
from strgz.effects import ABSENT
from strgz.engine import current_agent
from strgz.server import build_world
from strgz.services import calendar, gmail, mailpit

# --- fake Google Calendar / Gmail clients -------------------------------------------------------


class _HttpError(Exception):
    def __init__(self, status: int):
        self.resp = SimpleNamespace(status=status)


class FakeCalendar:
    def __init__(self):
        self.events_by_id: dict[str, dict] = {}
        self._n = 0

    def events(self):
        return self

    def insert(self, calendarId, body, sendUpdates="none"):
        self._n += 1
        eid = f"ev_{self._n}"
        ev = {
            "id": eid,
            "summary": body.get("summary", ""),
            "start": dict(body.get("start") or {}),
            "end": dict(body.get("end") or {}),
            "attendees": list(body.get("attendees") or []),
            "status": "confirmed",
            "sendUpdates": sendUpdates,
        }
        self.events_by_id[eid] = ev

        class _Call:
            def execute(_self):
                return dict(ev)

        return _Call()

    def patch(self, calendarId, eventId, body):
        ev = self.events_by_id[eventId]
        if "summary" in body:
            ev["summary"] = body["summary"]
        if "start" in body:
            ev["start"] = dict(body["start"])
        if "end" in body:
            ev["end"] = dict(body["end"])

        class _Call:
            def execute(_self):
                return dict(ev)

        return _Call()

    def delete(self, calendarId, eventId, sendUpdates="none"):
        if eventId not in self.events_by_id:
            raise _HttpError(404)
        del self.events_by_id[eventId]

        class _Call:
            def execute(_self):
                return None

        return _Call()

    def get(self, calendarId, eventId):
        if eventId not in self.events_by_id:
            raise _HttpError(404)
        ev = self.events_by_id[eventId]

        class _Call:
            def execute(_self):
                return dict(ev)

        return _Call()


class FakeGmail:
    def __init__(self):
        self.store_drafts: dict[str, dict] = {}
        self.store_messages: dict[str, dict] = {}
        self._n = 0

    def users(self):
        return self

    def drafts(self):
        return self

    def messages(self):
        return self

    def create(self, userId, body):
        self._n += 1
        did = f"draft_{self._n}"
        raw = body["message"]["raw"]
        self.store_drafts[did] = {
            "id": did,
            "message": {"raw": raw, "payload": _payload_from_raw(raw)},
        }

        class _Call:
            def execute(_self):
                return {"id": did}

        return _Call()

    def get(self, userId, id, format="full"):
        if id not in self.store_drafts:
            raise _HttpError(404)
        d = self.store_drafts[id]

        class _Call:
            def execute(_self):
                return dict(d)

        return _Call()

    def delete(self, userId, id):
        self.store_drafts.pop(id, None)

        class _Call:
            def execute(_self):
                return None

        return _Call()

    def send(self, userId, body):
        # drafts().send({id}) or messages().send({raw})
        self._n += 1
        mid = f"msg_{self._n}"
        if "id" in body:  # draft send
            d = self.store_drafts.pop(body["id"])
            subject = _header(d["message"]["payload"], "Subject") or ""
            to = _header(d["message"]["payload"], "To") or ""
            self.store_messages[mid] = {"id": mid, "to": to, "subject": subject, "trashed": False}
        else:
            payload = _payload_from_raw(body["raw"])
            self.store_messages[mid] = {
                "id": mid,
                "to": _header(payload, "To") or "",
                "subject": _header(payload, "Subject") or "",
                "trashed": False,
            }

        class _Call:
            def execute(_self):
                return {"id": mid}

        return _Call()

    def trash(self, userId, id):
        if id not in self.store_messages:
            raise _HttpError(404)
        self.store_messages[id]["trashed"] = True

        class _Call:
            def execute(_self):
                return {"id": id}

        return _Call()


def _payload_from_raw(raw: str) -> dict:
    import base64
    from email import message_from_bytes

    msg = message_from_bytes(base64.urlsafe_b64decode(raw))
    return {"headers": [{"name": k, "value": v} for k, v in msg.items()]}


def _header(payload: dict, name: str) -> str | None:
    name_l = name.lower()
    for h in payload.get("headers") or []:
        if h.get("name", "").lower() == name_l:
            return h.get("value")
    return None


# --- fixtures -----------------------------------------------------------------------------------


@pytest.fixture
def token_file(tmp_path):
    p = tmp_path / "google_token.json"
    p.write_text("{}")
    return p


@pytest.fixture
def google_world(tmp_path, token_file, monkeypatch):
    """Calendar + Gmail mounted (token present); Mailpit stays off."""
    fake_cal = FakeCalendar()
    fake_mail = FakeGmail()
    monkeypatch.setattr(calendar, "_service", lambda: fake_cal)
    monkeypatch.setattr(calendar, "HttpError", _HttpError)
    monkeypatch.setattr(calendar, "configured", lambda: True)
    monkeypatch.setattr(gmail, "_service", lambda: fake_mail)
    monkeypatch.setattr(gmail, "HttpError", _HttpError)
    monkeypatch.setattr(gmail, "configured", lambda: True)
    monkeypatch.setattr(mailpit, "configured", lambda: False)

    cfg = Settings(
        _env_file=None,
        strgz_db=str(tmp_path / "j.sqlite"),
        strgz_hold_seconds=30,
        strgz_confirm_timeout=1,
        strgz_demo=False,
        google_token=str(token_file),
        mailpit_api_url="",
    )
    w = build_world(cfg)
    w._fake_cal = fake_cal  # type: ignore[attr-defined]
    w._fake_mail = fake_mail  # type: ignore[attr-defined]
    assert "calendar" in w.mounted and "gmail" in w.mounted
    assert "mailpit" not in w.mounted
    return w


@pytest.fixture
def mailpit_world(tmp_path, monkeypatch):
    """Mailpit mounted (no Google token); SMTP is mocked."""
    mailpit.reset()
    sent_via_smtp: list[dict] = []

    def fake_smtp(to, subject, body):
        mid = mailpit._id("mail")
        sent_via_smtp.append({"message_id": mid, "to": to, "subject": subject, "body": body})
        mailpit.SENT[mid] = sent_via_smtp[-1]
        return mid

    monkeypatch.setattr(mailpit, "_smtp_send", fake_smtp)
    monkeypatch.setattr(mailpit, "configured", lambda: True)
    monkeypatch.setattr(calendar, "configured", lambda: False)
    monkeypatch.setattr(gmail, "configured", lambda: False)

    cfg = Settings(
        _env_file=None,
        strgz_db=str(tmp_path / "j.sqlite"),
        strgz_hold_seconds=30,
        strgz_confirm_timeout=1,
        strgz_demo=False,
        google_token=str(tmp_path / "missing-token.json"),
        mailpit_api_url="http://127.0.0.1:8025",
        mailpit_smtp_host="127.0.0.1",
        mailpit_smtp_port=1025,
    )
    w = build_world(cfg)
    w._smtp = sent_via_smtp  # type: ignore[attr-defined]
    assert "mailpit" in w.mounted
    assert "gmail" not in w.mounted
    return w


async def call(w, ns: str, tool: str, **args):
    token = current_agent.set("test")
    try:
        return (await w.mcp.call_tool(f"{ns}_{tool}", args)).structured_content
    finally:
        current_agent.reset(token)


# --- calendar -----------------------------------------------------------------------------------


async def test_calendar_create_no_guests_green_then_rewind_absent(google_world):
    w = google_world
    ev = await call(w, "calendar", "create_event",
                    title="Focus", start_iso="2026-12-18T09:00:00Z", end_iso="2026-12-18T10:00:00Z")
    row = w.journal.all()[0]
    assert row["colour"] == "green"
    assert row["note"] is None
    assert await call(w, "calendar", "get_event", event_id=ev["event_id"]) == {
        "exists": True, "title": "Focus", "start": "2026-12-18T09:00:00Z", "end": "2026-12-18T10:00:00Z",
    }

    [undone] = await w.engine.rewind(0)
    assert undone["status"] == "undone" and undone["verify"]["ok"]
    assert await call(w, "calendar", "get_event", event_id=ev["event_id"]) == ABSENT


async def test_calendar_create_with_guests_amber_then_rewind(google_world):
    w = google_world
    ev = await call(
        w, "calendar", "create_event",
        title="Coffee", start_iso="2026-12-18T09:00:00Z", end_iso="2026-12-18T09:30:00Z",
        guests=["anna@example.com"],
    )
    row = w.journal.all()[0]
    assert row["colour"] == "amber"
    assert "cancellation" in (row["note"] or "")
    assert row["undo"]["args"]["send_updates"] == "all"

    [undone] = await w.engine.rewind(0)
    assert undone["status"] == "undone"
    assert await call(w, "calendar", "get_event", event_id=ev["event_id"]) == ABSENT
    assert w._fake_cal.events_by_id == {}


async def test_calendar_human_edit_conflict_keep_and_overwrite(google_world):
    w = google_world
    ev = await call(w, "calendar", "create_event",
                    title="Coffee", start_iso="2026-12-18T09:00:00Z", end_iso="2026-12-18T10:00:00Z")
    # Human edits outside the agent
    w._fake_cal.events_by_id[ev["event_id"]]["summary"] = "Coffee at 10"

    [row] = await w.engine.rewind(0)
    assert row["status"] == "conflict"
    assert "Coffee at 10" in row["verify"]["diff"]
    assert ev["event_id"] in w._fake_cal.events_by_id

    kept = await w.engine.resolve_conflict(row["id"], "keep")
    assert kept["status"] == "done"
    assert w._fake_cal.events_by_id[ev["event_id"]]["summary"] == "Coffee at 10"

    # Fresh create + conflict → overwrite
    ev2 = await call(w, "calendar", "create_event",
                     title="Sync", start_iso="2026-12-18T11:00:00Z", end_iso="2026-12-18T12:00:00Z")
    w._fake_cal.events_by_id[ev2["event_id"]]["summary"] = "Sync (moved)"
    [conflict] = await w.engine.rewind(kept["id"])
    assert conflict["status"] == "conflict"
    overwritten = await w.engine.resolve_conflict(conflict["id"], "overwrite")
    assert overwritten["status"] == "undone"
    assert ev2["event_id"] not in w._fake_cal.events_by_id


async def test_calendar_update_restores_snapshot(google_world):
    w = google_world
    ev = await call(w, "calendar", "create_event",
                    title="Coffee", start_iso="2026-12-18T09:00:00Z", end_iso="2026-12-18T10:00:00Z")
    created_id = w.journal.all()[0]["id"]
    await call(w, "calendar", "update_event", event_id=ev["event_id"], title="Tea")

    await w.engine.rewind(created_id)

    assert await call(w, "calendar", "get_event", event_id=ev["event_id"]) == {
        "exists": True, "title": "Coffee", "start": "2026-12-18T09:00:00Z", "end": "2026-12-18T10:00:00Z",
    }


# --- gmail --------------------------------------------------------------------------------------


async def test_gmail_hold_rewind_deletes_draft(google_world):
    w = google_world
    await call(w, "gmail", "send_email", to="x@y", subject="Heating", body="broken")
    row = w.journal.all()[0]
    assert (row["status"], row["colour"]) == ("held", "green")
    assert len(w._fake_mail.store_drafts) == 1

    [undone] = await w.engine.rewind(0)
    assert undone["status"] == "undone"
    assert w._fake_mail.store_drafts == {} and w._fake_mail.store_messages == {}


async def test_gmail_release_turns_red_rewind_compensates(google_world):
    w = google_world
    await call(w, "gmail", "send_email", to="x@y", subject="Heating", body="broken")
    row_id = w.journal.all()[0]["id"]

    released = await w.engine.release(row_id)
    assert (released["status"], released["colour"]) == ("done", "red")
    assert len(w._fake_mail.store_messages) == 1
    assert w._fake_mail.store_drafts == {}

    [row] = await w.engine.rewind(0)
    assert row["status"] == "compensated"
    assert any(m["subject"].startswith("Correction") for m in w._fake_mail.store_messages.values())
    assert any(m["trashed"] for m in w._fake_mail.store_messages.values())


# --- mailpit ------------------------------------------------------------------------------------


async def test_mailpit_hold_rewind_and_release_compensate(mailpit_world):
    w = mailpit_world
    await call(w, "mailpit", "send_email", to="x@y", subject="Heating", body="broken")
    row = w.journal.all()[0]
    assert (row["status"], row["colour"]) == ("held", "green")
    assert len(mailpit.DRAFTS) == 1 and w._smtp == []

    [undone] = await w.engine.rewind(0)
    assert undone["status"] == "undone"
    assert mailpit.DRAFTS == {}

    await call(w, "mailpit", "send_email", to="x@y", subject="Heating", body="broken")
    row_id = w.journal.all()[-1]["id"]
    released = await w.engine.release(row_id)
    assert (released["status"], released["colour"]) == ("done", "red")
    assert len(w._smtp) == 1 and w._smtp[0]["subject"] == "Heating"

    [row] = await w.engine.rewind(undone["id"])
    assert row["status"] == "compensated"
    assert any(m["subject"].startswith("Correction") for m in w._smtp)
