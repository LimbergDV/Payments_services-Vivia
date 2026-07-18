"""Puerto (interfaz) del repositorio de pagos + idempotencia de eventos.

Capa DOMAIN.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.payment import Payment


class PaymentRepository(ABC):
    @abstractmethod
    def save(self, payment: Payment) -> None:
        """Crea o actualiza un pago."""
        ...

    @abstractmethod
    def get_by_session_id(self, stripe_session_id: str) -> Payment | None:
        ...

    @abstractmethod
    def list_by_user(self, user_id: UUID) -> list[Payment]:
        ...

    # --- Idempotencia de webhooks ---
    @abstractmethod
    def mark_event_processed(self, event_id: str) -> bool:
        """Registra el `event_id` de Stripe.

        Devuelve True si es la primera vez (se debe procesar) y False si ya
        estaba registrado (evento duplicado -> ignorar).
        """
        ...
