"""Caso de uso: procesar un evento (webhook) de Stripe.

Capa APPLICATION. Corazón del flujo asíncrono (OXXO/SPEI) y del instantáneo
(tarjeta). Aplica idempotencia y, si corresponde, otorga premium y notifica a
Spring.
"""
from __future__ import annotations

import logging
from datetime import datetime
from uuid import UUID

from app.application.ports.backend_notifier import BackendNotifier
from app.application.ports.payment_gateway import PaymentGateway, WebhookEvent
from app.domain.entities.payment import Payment, PaymentStatus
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
# Únicos tipos que este handler procesa. Stripe emite además charge.*,
# payment_intent.* del mismo pago; esos se ignoran sin buscar el pago.
_HANDLED_EVENTS = _SUCCESS_EVENTS | {_COMPLETED_EVENT} | _FAIL_EVENTS | _EXPIRE_EVENTS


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

        # 2. Descartar los tipos que no procesamos (charge.*, payment_intent.*).
        if event.type not in _HANDLED_EVENTS:
            logger.debug("Evento no procesado, se ignora: %s", event.type)
            return

        # 3. Idempotencia: si ya procesamos este event_id, salir.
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
            # p.ej. "checkout.session.completed" de OXXO/SPEI (aún unpaid): el
            # voucher ya existe; guardamos su referencia/URL para mostrárselos al
            # usuario. El pago sigue PENDING hasta que entre el dinero.
            self._store_voucher(payment, event)

    def _store_voucher(self, payment: Payment, event: WebhookEvent) -> None:
        if event.reference:
            payment.reference = event.reference
        if event.voucher_url:
            payment.voucher_url = event.voucher_url
        if event.payment_intent_id:
            payment.stripe_payment_intent_id = event.payment_intent_id
        self._payments.save(payment)
        logger.info("Voucher guardado para session %s (pago pendiente)", event.session_id)

    def _grant_premium(self, user_id: UUID) -> None:
        access = self._premium.get(user_id) or PremiumAccess(user_id=user_id)
        access.extend(self._premium_days)
        self._premium.save(access)
        assert access.premium_until is not None
        self._notify_backend(user_id, access.premium_until)

    def _notify_backend(self, user_id: UUID, premium_until: datetime) -> None:
        # El premium YA se otorgó localmente. Si Spring está caído, lo registramos
        # y seguimos: el webhook debe responder 200 igual (Stripe no reintenta en
        # vano). Se endurecerá cuando conectemos Spring de verdad.
        try:
            self._notifier.notify_premium_updated(user_id, premium_until)
        except Exception:  # noqa: BLE001 - resiliencia deliberada del webhook
            logger.exception(
                "No se pudo notificar a Spring (premium ya otorgado localmente): user=%s",
                user_id,
            )
