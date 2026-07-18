"""Caso de uso: procesar un evento (webhook) de Stripe.

Capa APPLICATION. Corazón del flujo asíncrono (OXXO/SPEI) y del instantáneo
(tarjeta). Aplica idempotencia y, si corresponde, otorga premium y notifica a
Spring.
"""
from __future__ import annotations

import logging
from uuid import UUID

from app.application.ports.backend_notifier import BackendNotifier
from app.application.ports.payment_gateway import PaymentGateway, WebhookEvent
from app.domain.entities.payment import PaymentStatus
from app.domain.entities.premium_access import PremiumAccess
from app.domain.repositories.payment_repository import PaymentRepository
from app.domain.repositories.premium_access_repository import PremiumAccessRepository

logger = logging.getLogger(__name__)

# Eventos que confirman que el dinero YA entró -> otorgan premium.
_SUCCESS_EVENTS = {
    "checkout.session.async_payment_succeeded",  # OXXO / SPEI pagado
}
# "checkout.session.completed" solo otorga si payment_status == "paid" (tarjeta).
_COMPLETED_EVENT = "checkout.session.completed"
_FAIL_EVENTS = {"checkout.session.async_payment_failed"}
_EXPIRE_EVENTS = {"checkout.session.expired"}


class HandleStripeEvent:
    def __init__(
        self,
        gateway: PaymentGateway,
        payments: PaymentRepository,
        premium: PremiumAccessRepository,
        notifier: BackendNotifier,
        premium_days: int,
    ) -> None:
        self._gateway = gateway
        self._payments = payments
        self._premium = premium
        self._notifier = notifier
        self._premium_days = premium_days

    def execute(self, payload: bytes, signature: str) -> None:
        # 1. Verificar firma y obtener un evento neutral. Lanza
        #    WebhookVerificationError si la firma es inválida.
        event: WebhookEvent = self._gateway.verify_and_parse_webhook(payload, signature)

        # 2. Idempotencia: si ya procesamos este event_id, salir.
        if not self._payments.mark_event_processed(event.event_id):
            logger.info("Evento duplicado ignorado: %s", event.event_id)
            return

        # 3. Localizar el pago por el session_id.
        if not event.session_id:
            logger.info("Evento sin session_id, se ignora: %s", event.type)
            return
        payment = self._payments.get_by_session_id(event.session_id)
        if payment is None:
            logger.warning("Pago no encontrado para session %s", event.session_id)
            return

        # 4. Decidir según el tipo de evento.
        grants_premium = event.type in _SUCCESS_EVENTS or (
            event.type == _COMPLETED_EVENT and event.payment_status == "paid"
        )

        if grants_premium:
            payment.mark_succeeded()
            payment.stripe_payment_intent_id = event.payment_intent_id
            self._payments.save(payment)
            self._grant_premium(payment.user_id)
        elif event.type in _FAIL_EVENTS:
            payment.status = PaymentStatus.FAILED
            self._payments.save(payment)
        elif event.type in _EXPIRE_EVENTS:
            payment.status = PaymentStatus.EXPIRED
            self._payments.save(payment)
        else:
            # p.ej. "checkout.session.completed" de OXXO/SPEI (aún unpaid):
            # el voucher ya existe pero el pago sigue PENDING. Nada que otorgar.
            logger.info("Evento sin efecto de premium: %s", event.type)

    def _grant_premium(self, user_id: UUID) -> None:
        access = self._premium.get(user_id) or PremiumAccess(user_id=user_id)
        access.extend(self._premium_days)
        self._premium.save(access)
        # Notificar al backend Spring (con reintentos dentro del notifier).
        assert access.premium_until is not None
        self._notifier.notify_premium_updated(user_id, access.premium_until)
