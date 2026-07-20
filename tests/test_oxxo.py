"""Tests del flujo OXXO (asíncrono): parámetros, referencia y eventos."""
from __future__ import annotations

from uuid import uuid4

import stripe

from app.application.ports.payment_gateway import CheckoutRequest, WebhookEvent
from app.application.use_cases.handle_stripe_event import HandleStripeEvent
from app.domain.entities.payment import Payment, PaymentMethod, PaymentStatus
from app.infrastructure.stripe.stripe_gateway import StripeGateway
from tests.fakes import FailingNotifier, FakeGateway, FakePaymentRepo, FakePremiumRepo


class _FakeSession:
    url = "https://checkout.stripe.test/cs_1"
    id = "cs_1"


class _FakePI:
    """Simula el PaymentIntent de Stripe: .to_dict() con next_action de OXXO."""

    def to_dict(self):
        return {
            "next_action": {
                "oxxo_display_details": {
                    "number": "93000012345678",
                    "hosted_voucher_url": "https://payments.stripe.test/voucher/abc",
                }
            }
        }


def test_extract_voucher_saca_numero_y_url(monkeypatch):
    monkeypatch.setattr(stripe.PaymentIntent, "retrieve", lambda pi_id: _FakePI())
    session = {"payment_intent": "pi_1", "payment_status": "unpaid"}
    number, url = StripeGateway()._extract_voucher(session)
    assert number == "93000012345678"
    assert url == "https://payments.stripe.test/voucher/abc"


def test_create_checkout_oxxo_pasa_email_y_expiracion(monkeypatch):
    captured: dict = {}
    monkeypatch.setattr(
        stripe.checkout.Session,
        "create",
        lambda **kw: (captured.update(kw), _FakeSession())[1],
    )
    req = CheckoutRequest(
        user_id=uuid4(), method=PaymentMethod.OXXO, price_id="price_1",
        customer_email="cliente@vivia-test.mx",
    )
    StripeGateway().create_checkout(req)
    assert captured["payment_method_types"] == ["oxxo"]
    assert captured["customer_email"] == "cliente@vivia-test.mx"
    assert captured["payment_method_options"]["oxxo"]["expires_after_days"] == 3


def _oxxo_uc(payments, premium, event):
    return HandleStripeEvent(
        gateway=FakeGateway(event), payments=payments, premium=premium,
        notifier=FailingNotifier(), premium_days=30,
    )


def _pending_oxxo(user_id):
    return Payment(
        user_id=user_id, method=PaymentMethod.OXXO, amount=250.0,
        status=PaymentStatus.PENDING, stripe_session_id="cs_oxxo",
    )


def test_completed_unpaid_guarda_referencia_y_sigue_pendiente():
    user_id = uuid4()
    payments, premium = FakePaymentRepo([_pending_oxxo(user_id)]), FakePremiumRepo()
    event = WebhookEvent(
        event_id="evt_o1", type="checkout.session.completed", session_id="cs_oxxo",
        payment_intent_id="pi_o1", payment_status="unpaid",
        reference="93000012345678", voucher_url="https://stripe.test/voucher",
    )
    _oxxo_uc(payments, premium, event).execute(payload=b"{}", signature="s")

    saved = payments.list_by_user(user_id)[0]
    assert saved.status is PaymentStatus.PENDING
    assert saved.reference == "93000012345678"
    assert saved.voucher_url == "https://stripe.test/voucher"
    assert premium.get(user_id) is None  # aún sin premium


def test_async_payment_succeeded_otorga_premium():
    user_id = uuid4()
    payments, premium = FakePaymentRepo([_pending_oxxo(user_id)]), FakePremiumRepo()
    event = WebhookEvent(
        event_id="evt_o2", type="checkout.session.async_payment_succeeded",
        session_id="cs_oxxo", payment_intent_id="pi_o1", payment_status=None,
    )
    _oxxo_uc(payments, premium, event).execute(payload=b"{}", signature="s")

    assert payments.list_by_user(user_id)[0].status is PaymentStatus.SUCCEEDED
    assert premium.get(user_id).is_active() is True


def test_expired_marca_expired_sin_premium():
    user_id = uuid4()
    payments, premium = FakePaymentRepo([_pending_oxxo(user_id)]), FakePremiumRepo()
    event = WebhookEvent(
        event_id="evt_o3", type="checkout.session.expired", session_id="cs_oxxo",
        payment_intent_id="pi_o1", payment_status=None,
    )
    _oxxo_uc(payments, premium, event).execute(payload=b"{}", signature="s")

    assert payments.list_by_user(user_id)[0].status is PaymentStatus.EXPIRED
    assert premium.get(user_id) is None
