"""Stripe payments, test mode only: authorise, don't charge.

`charge` creates a PaymentIntent with capture_method=manual: the card is authorised and no money moves. The
proxy holds it like an email. Undo inside the hold cancels the PaymentIntent, which releases the authorisation
(green). When the hold ends the payment is captured; from then on undo is a full refund (amber: the customer
sees both the charge and the refund on their statement).

The module is named `stripe_` so it doesn't shadow the SDK; the proxy namespace is `stripe`.
"""

from contextlib import asynccontextmanager

import stripe
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from ..config import settings
from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("stripe")
READS = {"get_payment"}

_client_cache: stripe.StripeClient | None = None


def configured() -> bool:
    return settings.stripe_secret_key.startswith(("sk_test_", "rk_test_"))  # never a live key


def _client() -> stripe.StripeClient:
    global _client_cache
    if _client_cache is None:
        _client_cache = stripe.StripeClient(settings.stripe_secret_key, max_network_retries=2)
    return _client_cache


def _cents(eur: float) -> int:
    return round(eur * 100)


def _eur(cents: int) -> float:
    return cents / 100


@asynccontextmanager
async def _errors():
    try:
        yield
    except stripe.StripeError as e:
        raise ToolError(f"Stripe: {e.user_message or e}") from e


@mcp.tool
async def charge(amount_eur: float, customer: str, description: str = "") -> dict:
    """Charge a customer in EUR. The card is authorised now; the money is only captured later."""
    if amount_eur < 0.5:
        raise ToolError("Stripe charges start at €0.50")
    params: dict = {
        "amount": _cents(amount_eur),
        "currency": "eur",
        "capture_method": "manual",
        "confirm": True,
        "payment_method": settings.stripe_payment_method,
        "automatic_payment_methods": {"enabled": True, "allow_redirects": "never"},
        "description": description or f"Charge for {customer}",
        "metadata": {"customer_name": customer, "via": "strgz"},
    }
    if settings.stripe_customer_id:
        params["customer"] = settings.stripe_customer_id
    async with _errors():
        pi = await _client().v1.payment_intents.create_async(params)
        if pi.status != "requires_capture":  # e.g. 3-D Secure: don't leave a half-done payment behind
            await _client().v1.payment_intents.cancel_async(pi.id)
            raise ToolError(f"Stripe: the card was not authorised ({pi.status}); nothing was charged")
    return {"payment_id": pi.id, "amount_eur": _eur(pi.amount), "customer": customer, "status": pi.status}


@mcp.tool
async def capture_payment(payment_id: str) -> dict:
    """Capture an authorised payment: the money really moves."""
    async with _errors():
        pi = await _client().v1.payment_intents.capture_async(payment_id)
    return {"status": pi.status, "captured_eur": _eur(pi.amount_received)}


@mcp.tool
async def cancel_payment(payment_id: str) -> dict:
    """Cancel an authorised payment; the hold on the card is released."""
    async with _errors():
        pi = await _client().v1.payment_intents.cancel_async(
            payment_id, {"cancellation_reason": "requested_by_customer"})
    return {"payment_id": pi.id, "status": pi.status}


@mcp.tool
async def refund_payment(payment_id: str) -> dict:
    """Refund a captured payment in full."""
    async with _errors():
        refund = await _client().v1.refunds.create_async(
            {"payment_intent": payment_id, "reason": "requested_by_customer", "metadata": {"via": "strgz"}})
    return {"refund_id": refund.id, "status": refund.status, "refunded_eur": _eur(refund.amount)}


@mcp.tool
async def get_payment(payment_id: str) -> dict:
    """Read a payment."""
    async with _errors():
        try:
            pi = await _client().v1.payment_intents.retrieve_async(payment_id, {"expand": ["latest_charge"]})
        except stripe.InvalidRequestError as e:
            if e.code != "resource_missing":
                raise
            return ABSENT
    ch = pi.latest_charge
    # Cancelling an uncaptured payment marks its charge refunded too; only money that moved counts here.
    refunded = ch.amount_refunded if ch is not None and ch.captured else 0
    return {"exists": True, "status": pi.status, "amount_eur": _eur(pi.amount),
            "captured_eur": _eur(pi.amount_received), "refunded_eur": _eur(refunded)}


# --- undo plans -----------------------------------------------------------------------------------

def _charge(a: dict, r: dict, _b) -> UndoPlan:
    amount, pid = r["amount_eur"], r["payment_id"]
    return UndoPlan(
        title=f"Charge {r['customer']} €{amount:.2f}",
        colour="green",
        undo=Call("cancel_payment", {"payment_id": pid}),
        undo_label="Cancel payment, release the authorisation",
        read=Call("get_payment", {"payment_id": pid}),
        expect={"exists": True, "status": "canceled", "amount_eur": amount, "captured_eur": 0.0,
                "refunded_eur": 0.0},
        note="Authorised, not captured: the card is only reserved until the hold ends",
        hold=True,
        release=Call("capture_payment", {"payment_id": pid}),
    )


def _captured(a: dict, r: dict, released: dict) -> UndoPlan:
    amount, pid, captured = r["amount_eur"], r["payment_id"], released["captured_eur"]
    return UndoPlan(
        title=f"Charge {r['customer']} €{amount:.2f}",
        colour="amber",
        undo=Call("refund_payment", {"payment_id": pid}),
        undo_label=f"Refund €{captured:.2f}",
        read=Call("get_payment", {"payment_id": pid}),
        expect={"exists": True, "status": "succeeded", "amount_eur": amount, "captured_eur": captured,
                "refunded_eur": captured},
        note=f"Captured: {r['customer']} sees the charge and the refund on their statement",
    )


EFFECTS = {
    "charge": EffectSpec(plan=_charge, on_release=_captured),
}
# capture_payment, cancel_payment and refund_payment are undo-side tools: the engine calls them without
# middleware, and an agent calling one directly is logged as honest red.
