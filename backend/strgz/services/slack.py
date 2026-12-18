"""Slack Web API wrapper: post/edit as the bot, delete on undo, re-read for verification."""

from fastmcp import FastMCP
from slack_sdk.web.async_client import AsyncWebClient

from ..config import settings
from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("slack")
READS = {"get_message"}

_client: AsyncWebClient | None = None
_channel_cache: dict[str, str] = {}


def configured() -> bool:
    return bool(settings.slack_bot_token)


def _slack() -> AsyncWebClient:
    global _client
    if _client is None:
        _client = AsyncWebClient(token=settings.slack_bot_token)
    return _client


async def _resolve_channel(channel: str) -> str:
    """Map #name (or name) to a channel ID; IDs starting with C/G pass through."""
    if channel.startswith(("C", "G")):
        return channel
    key = channel.lstrip("#").lower()
    if key in _channel_cache:
        return _channel_cache[key]
    cursor = None
    while True:
        kwargs: dict = {"types": "public_channel,private_channel", "limit": 200}
        if cursor:
            kwargs["cursor"] = cursor
        resp = await _slack().conversations_list(**kwargs)
        for ch in resp["channels"]:
            _channel_cache[ch["name"].lower()] = ch["id"]
        cursor = (resp.get("response_metadata") or {}).get("next_cursor") or None
        if not cursor:
            break
    if key not in _channel_cache:
        default = settings.slack_channel
        if default:
            if default.startswith(("C", "G")):
                return default
            default_key = default.lstrip("#").lower()
            if default_key in _channel_cache:
                return _channel_cache[default_key]
        raise ValueError(f"Slack channel not found: {channel}")
    return _channel_cache[key]


@mcp.tool
async def post_message(text: str, channel: str | None = None) -> dict:
    """Post a message as the bot. Channel defaults to SLACK_CHANNEL."""
    ch = await _resolve_channel(channel or settings.slack_channel)
    resp = await _slack().chat_postMessage(channel=ch, text=text)
    return {"channel": resp["channel"], "ts": resp["ts"], "text": text}


@mcp.tool
async def edit_message(channel: str, ts: str, text: str) -> dict:
    """Edit one of the bot's messages."""
    ch = await _resolve_channel(channel)
    await _slack().chat_update(channel=ch, ts=ts, text=text)
    return {"channel": ch, "ts": ts, "text": text}


@mcp.tool
async def delete_message(channel: str, ts: str) -> dict:
    """Delete one of the bot's messages (undo-side)."""
    ch = await _resolve_channel(channel)
    await _slack().chat_delete(channel=ch, ts=ts)
    return {"deleted": True, "channel": ch, "ts": ts}


@mcp.tool
async def get_message(channel: str, ts: str) -> dict:
    """Read a message by channel + ts. Normalised for undo verification."""
    ch = await _resolve_channel(channel)
    resp = await _slack().conversations_history(
        channel=ch, latest=ts, oldest=ts, inclusive=True, limit=1
    )
    messages = resp.get("messages") or []
    if messages and messages[0].get("ts") == ts:
        return {"exists": True, "text": messages[0].get("text", "")}
    return ABSENT


def _post_message(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Post in {r['channel']}: {r['text']}",
        colour="green",
        undo=Call("delete_message", {"channel": r["channel"], "ts": r["ts"]}),
        undo_label="Delete message",
        read=Call("get_message", {"channel": r["channel"], "ts": r["ts"]}),
        expect=ABSENT,
    )


def _edit_message(a: dict, r: dict, before: dict) -> UndoPlan:
    return UndoPlan(
        title=f"Edit message to “{a['text']}”",
        colour="green",
        undo=Call("edit_message", {"channel": a["channel"], "ts": a["ts"], "text": before["text"]}),
        undo_label=f"Restore “{before['text']}”",
        read=Call("get_message", {"channel": a["channel"], "ts": a["ts"]}),
    )


EFFECTS = {
    "post_message": EffectSpec(plan=_post_message),
    "edit_message": EffectSpec(
        plan=_edit_message,
        read_before=lambda a: Call("get_message", {"channel": a["channel"], "ts": a["ts"]}),
    ),
}
