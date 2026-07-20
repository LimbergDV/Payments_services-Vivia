"""Regresión: parsear el webhook cuando `data.object` es un StripeObject.

Bug real: `event["data"]["object"].get("id")` reventaba con AttributeError
porque el __getattr__ de StripeObject intercepta el atributo "get". El gateway
ahora lo convierte a dict plano antes de usar .get().
"""
from __future__ import annotations

import stripe

from app.infrastructure.stripe.stripe_gateway import StripeGateway


def test_parse_webhook_con_stripe_object(monkeypatch):
    raw = {
        "id": "evt_1",
        "type": "checkout.session.completed",
        "data": {
            "object": {"id": "cs_1", "payment_intent": "pi_1", "payment_status": "paid"}
        },
    }
    event = stripe.Event.construct_from(raw, "sk_test")  # data.object -> StripeObject
    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda **kw: event)

    parsed = StripeGateway().verify_and_parse_webhook(b"{}", "sig")

    assert parsed.session_id == "cs_1"
    assert parsed.payment_intent_id == "pi_1"
    assert parsed.payment_status == "paid"
