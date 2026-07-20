"""Fakes en memoria de los puertos, para probar la API sin BD ni Stripe."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.application.ports.backend_notifier import BackendNotifier
from app.application.ports.payment_gateway import (
    CheckoutResult,
    PaymentGateway,
    WebhookEvent,
)
from app.domain.entities.payment import Payment
from app.domain.entities.premium_access import PremiumAccess
from app.domain.repositories.payment_repository import PaymentRepository
from app.domain.repositories.premium_access_repository import PremiumAccessRepository


class FakePremiumRepo(PremiumAccessRepository):
    def __init__(self, access: PremiumAccess | None = None) -> None:
        self._access = access

    def get(self, user_id: UUID) -> PremiumAccess | None:
        return self._access

    def save(self, access: PremiumAccess) -> None:
        self._access = access


class FakePaymentRepo(PaymentRepository):
    def __init__(self, payments: list[Payment] | None = None) -> None:
        self._payments = payments or []

    def save(self, payment: Payment) -> None:
        self._payments.append(payment)

    def get_by_session_id(self, stripe_session_id: str) -> Payment | None:
        return next(
            (p for p in self._payments if p.stripe_session_id == stripe_session_id), None
        )

    def list_by_user(self, user_id: UUID) -> list[Payment]:
        return [p for p in self._payments if p.user_id == user_id]

    def mark_event_processed(self, event_id: str) -> bool:
        return True


class FailingNotifier(BackendNotifier):
    """Simula al backend Spring caído: siempre falla al notificar."""

    def notify_premium_updated(self, user_id: UUID, premium_until: datetime) -> None:
        raise RuntimeError("Spring caído")


class FakeGateway(PaymentGateway):
    """Gateway de prueba: devuelve un WebhookEvent fijo, sin verificar firma."""

    def __init__(self, event: WebhookEvent) -> None:
        self._event = event

    def create_checkout(self, request) -> CheckoutResult:
        return CheckoutResult(checkout_url="https://fake", stripe_session_id="cs_fake")

    def verify_and_parse_webhook(self, payload: bytes, signature: str) -> WebhookEvent:
        return self._event
