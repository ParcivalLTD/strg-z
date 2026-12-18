"""An in-memory Stripe API for offline tests: PaymentIntents (manual capture) and Refunds.

It follows Stripe's state machine and error shapes closely enough that the real SDK talks to it unchanged,
including the quirk that cancelling an uncaptured payment marks its charge as refunded.
Test cards: pm_card_visa authorises, pm_card_chargeDeclined declines, pm_card_authenticationRequired asks
for 3-D Secure.
"""

import itertools

import httpx
import stripe
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

CANCELABLE = {"requires_payment_method", "requires_capture", "requires_confirmation", "requires_action"}


def _error(status: int, type_: str, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"type": type_, "code": code, "message": message}}, status_code=status)


class FakeStripe:
    def __init__(self) -> None:
        self.intents: dict[str, dict] = {}
        self.charges: dict[str, dict] = {}
        self._ids = itertools.count(1)
        self.app = Starlette(routes=[
            Route("/v1/payment_intents", self._create, methods=["POST"]),
            Route("/v1/payment_intents/{id}", self._retrieve, methods=["GET"]),
            Route("/v1/payment_intents/{id}/cancel", self._cancel, methods=["POST"]),
            Route("/v1/payment_intents/{id}/capture", self._capture, methods=["POST"]),
            Route("/v1/refunds", self._refund, methods=["POST"]),
        ])

    def client(self) -> stripe.StripeClient:
        http = stripe.HTTPXClient()
        http._client_async = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app))
        return stripe.StripeClient("sk_test_fake", http_client=http, max_network_retries=0,
                                   base_addresses={"api": "http://stripe.test"})

    def _id(self, prefix: str) -> str:
        return f"{prefix}_fake{next(self._ids)}"

    # --- what a person does in the Stripe dashboard ---

    def capture_by_hand(self, pid: str) -> None:
        pi = self.intents[pid]
        pi.update(status="succeeded", amount_received=pi["amount"])
        self.charges[pi["latest_charge"]]["captured"] = True

    # --- API ---

    def _missing(self, pid: str) -> JSONResponse | None:
        if pid not in self.intents:
            return _error(404, "invalid_request_error", "resource_missing",
                          f"No such payment_intent: '{pid}'")
        return None

    async def _create(self, request: Request) -> JSONResponse:
        f = await request.form()
        pm = f.get("payment_method")
        amount = int(f["amount"])
        pi = {"id": self._id("pi"), "object": "payment_intent", "amount": amount, "amount_received": 0,
              "currency": f["currency"], "capture_method": f.get("capture_method", "automatic"),
              "description": f.get("description"), "status": "requires_capture", "latest_charge": None,
              "customer": f.get("customer"), "metadata": {"customer_name": f.get("metadata[customer_name]")}}
        assert f.get("confirm") == "true" and pi["capture_method"] == "manual"
        if pm == "pm_card_chargeDeclined":
            return _error(402, "card_error", "card_declined", "Your card was declined.")
        if pm == "pm_card_authenticationRequired":
            pi["status"] = "requires_action"
        else:
            ch = {"id": self._id("ch"), "object": "charge", "amount": amount, "captured": False,
                  "refunded": False, "amount_refunded": 0, "payment_intent": pi["id"]}
            self.charges[ch["id"]] = ch
            pi["latest_charge"] = ch["id"]
        self.intents[pi["id"]] = pi
        return JSONResponse(pi)

    async def _retrieve(self, request: Request) -> JSONResponse:
        pid = request.path_params["id"]
        if err := self._missing(pid):
            return err
        pi = dict(self.intents[pid])
        if "latest_charge" in request.query_params.getlist("expand[0]") and pi["latest_charge"]:
            pi["latest_charge"] = self.charges[pi["latest_charge"]]
        return JSONResponse(pi)

    async def _cancel(self, request: Request) -> JSONResponse:
        pid = request.path_params["id"]
        if err := self._missing(pid):
            return err
        pi = self.intents[pid]
        if pi["status"] not in CANCELABLE:
            return _error(400, "invalid_request_error", "payment_intent_unexpected_state",
                          f"You cannot cancel this PaymentIntent because it has a status of {pi['status']}.")
        pi["status"] = "canceled"
        if pi["latest_charge"]:
            self.charges[pi["latest_charge"]].update(refunded=True, amount_refunded=pi["amount"])
        return JSONResponse(pi)

    async def _capture(self, request: Request) -> JSONResponse:
        pid = request.path_params["id"]
        if err := self._missing(pid):
            return err
        if self.intents[pid]["status"] != "requires_capture":
            return _error(400, "invalid_request_error", "payment_intent_unexpected_state",
                          "This PaymentIntent could not be captured.")
        self.capture_by_hand(pid)
        return JSONResponse(self.intents[pid])

    async def _refund(self, request: Request) -> JSONResponse:
        f = await request.form()
        pid = f["payment_intent"]
        if err := self._missing(pid):
            return err
        pi = self.intents[pid]
        ch = self.charges.get(pi["latest_charge"] or "")
        if pi["status"] != "succeeded" or ch is None:
            return _error(400, "invalid_request_error", "charge_not_captured",
                          "This PaymentIntent has no captured charge to refund.")
        if ch["amount_refunded"] >= ch["amount"]:
            return _error(400, "invalid_request_error", "charge_already_refunded",
                          f"Charge {ch['id']} has already been refunded.")
        amount = ch["amount"] - ch["amount_refunded"]
        ch.update(refunded=True, amount_refunded=ch["amount"])
        return JSONResponse({"id": self._id("re"), "object": "refund", "amount": amount, "status": "succeeded",
                             "payment_intent": pid, "charge": ch["id"]})
