"""Eventos que el handler no procesa (charge.*, payment_intent.*) se ignoran.

Stripe emite varios eventos por un mismo pago (charge.succeeded,
payment_intent.succeeded, ...). Solo nos interesan los de checkout.session.*.
El resto debe descartarse limpiamente, SIN buscar el pago ni emitir el
warning "Pago no encontrado".
"""
from __future__ import annotations

import logging
from datetime import datetime
from uuid import UUID, uuid4

from app.application.ports.backend_notifier import BackendNotifier
from app.application.ports.payment_gateway import WebhookEvent
from app.application.use_cases.handle_stripe_event import HandleStripeEvent
from tests.fakes import FakeGateway, FakePaymentRepo, FakePremiumRepo


class _NoopNotifier(BackendNotifier):
    def notify_premium_updated(self, user_id: UUID, premium_until: datetime) -> None:
        raise AssertionError("no debe notificarse en un evento ignorado")


def _unhandled_event() -> WebhookEvent:
    return WebhookEvent(
        event_id="evt_charge_1",
        type="payment_intent.succeeded",
        session_id="pi_3TvXgQ",  # id que NO corresponde a ninguna session
        payment_intent_id="pi_3TvXgQ",
        payment_status="paid",
    )


def test_evento_no_procesado_se_ignora_sin_warning(caplog):
    premium = FakePremiumRepo()
    uc = HandleStripeEvent(
        gateway=FakeGateway(_unhandled_event()),
        payments=FakePaymentRepo([]),
        premium=premium,
        notifier=_NoopNotifier(),
        premium_days=30,
    )

    with caplog.at_level(logging.WARNING):
        uc.execute(payload=b"{}", signature="sig")

    assert "Pago no encontrado" not in caplog.text
    assert premium.get(uuid4()) is None
