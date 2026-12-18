# Brief C — Stripe Test Mode Wrapper (Authorise, Don't Charge)

**Branch:** `feat/stripe`
**Owner:** Grok Build Agent C (parallel with A, B, D)

## Goal
Implement `backend/strgz/services/stripe_.py` using the official `stripe` Python SDK (TEST MODE ONLY — refuse any key not starting with `sk_test_`), following `backend/strgz/effects.py` and `backend/strgz/services/demo.py`.

## Strict Contract (`backend/strgz/effects.py`)
- Expose `mcp = FastMCP("stripe")`, `EFFECTS`, `READS`, `configured() -> bool`.
- `configured()` returns `True` ONLY when `settings.stripe_secret_key.startswith("sk_test_")` (hard safety guard against live keys!).
- Do NOT edit `engine.py`, `journal.py`, or `effects.py`.

## Required Tools & Undo Plans

1. `charge(amount_eur: float, description: str, customer_id: str | None = None) -> dict`
   - Creates a Stripe `PaymentIntent` with:
     - `amount = int(round(amount_eur * 100))`
     - `currency = "eur"`
     - `capture_method = "manual"` (authorise, don't capture!)
     - `confirm = True`
     - `payment_method = settings.stripe_payment_method` (default `pm_card_visa`)
     - `customer = customer_id or settings.stripe_customer_id or None`
     - `automatic_payment_methods = {"enabled": True, "allow_redirects": "never"}`
   - Returns `{"payment_id": pi.id, "amount_eur": amount_eur, "status": pi.status, "description": description}`.
   - `UndoPlan`:
     - **green**
     - `title = f"Authorise €{amount_eur:.2f} · {description}"`
     - `undo = Call("cancel_payment", {"payment_id": pi.id})`
     - `undo_label = "Cancel authorisation (release hold)"`
     - `read = Call("get_payment", {"payment_id": pi.id})`
     - `expect = {"exists": True, "status": "canceled", "amount_cents": int(round(amount_eur * 100))}`
     - `note = "Authorised with capture_method=manual; rewind cancels cleanly with no statement charge"`

2. `capture_payment(payment_id: str) -> dict` (for demonstrating an already-captured charge turning **amber**!)
   - Calls `stripe.PaymentIntent.capture(payment_id)`.
   - `UndoPlan`:
     - **amber**
     - `title = f"Capture payment {payment_id}"`
     - `undo = Call("refund_payment", {"payment_id": payment_id})`
     - `undo_label = "Issue refund"`
     - `read = Call("get_payment", {"payment_id": payment_id})`
     - `expect = {"exists": True, "status": "refunded", "amount_cents": ...}`
     - `note = "Captured charge — refund returns money but appears on customer statement"`

3. Undo-side tools (NOT in `EFFECTS` or `READS`):
   - `cancel_payment(payment_id: str) -> dict`: calls `stripe.PaymentIntent.cancel(payment_id)`.
   - `refund_payment(payment_id: str) -> dict`: calls `stripe.Refund.create(payment_intent=payment_id)`.

4. Read tool (in `READS`):
   - `get_payment(payment_id: str) -> dict`: retrieves PaymentIntent; if `latest_charge` is refunded, normalise `status` to `"refunded"`, else `pi.status`. Returns `{"exists": True, "status": status, "amount_cents": pi.amount}` or `ABSENT`.

## Verification Gate (Must Pass Before Finishing)
Write `backend/tests/test_stripe.py` mocking `stripe.PaymentIntent` & `stripe.Refund`:
1. `configured()` rejects `sk_live_...` keys and accepts `sk_test_...`.
2. `charge` creates manual-capture PaymentIntent → rewind cancels it → re-read returns `status == "canceled"` → row status `undone` (green).
3. If someone captures the PaymentIntent outside the agent before rewind → `UNDO_CONFLICT` triggers cleanly!
4. `capture_payment` rewind issues refund → re-read shows `refunded` → status `undone` (amber).
5. Run `cd backend && uv run pytest -q && uv run ruff check strgz tests` — 100% pass.
