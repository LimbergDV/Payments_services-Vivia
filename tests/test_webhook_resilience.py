"""Si el backend Spring está caído, el webhook NO debe fallar.

El premium se otorga localmente antes de notificar; un fallo al avisar a Spring
se captura y se registra, pero `execute` termina sin lanzar (el webhook responde
200 y Stripe no reintenta en vano).
"""
from __future__ import annotations

from uuid import uuid4

from app.application.ports.payment_gateway import WebhookEvent
from app.application.use_cases.handle_stripe_event import HandleStripeEvent
from app.domain.entities.payment import Payment, PaymentMethod, PaymentStatus
from tests.fakes import FailingNotifier, FakeGateway, FakePaymentRepo, FakePremiumRepo


def _card_paid_event(session_id: str) -> WebhookEvent:
    return WebhookEvent(
        event_id="evt_test_1",
        type="checkout.session.completed",
        session_id=session_id,
        payment_intent_id="pi_test_1",
        payment_status="paid",
    )


def test_fallo_al_notificar_spring_no_tumba_el_webhook():
    user_id = uuid4()
    pago = Payment(
        user_id=user_id,
        method=PaymentMethod.CARD,
        amount=250.0,
        status=PaymentStatus.PENDING,
        stripe_session_id="cs_test_1",
    )
    payments = FakePaymentRepo([pago])
    premium = FakePremiumRepo()
    uc = HandleStripeEvent(
        gateway=FakeGateway(_card_paid_event("cs_test_1")),
        payments=payments,
        premium=premium,
        notifier=FailingNotifier(),  # Spring caído
        premium_days=30,
    )

    # No debe lanzar aunque el notifier falle.
    uc.execute(payload=b"{}", signature="sig")

    # El premium se otorgó localmente pese al fallo de notificación.
    assert payments.list_by_user(user_id)[0].status is PaymentStatus.SUCCEEDED
    assert premium.get(user_id).is_active() is True
