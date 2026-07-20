"""Caso de uso: listar el historial de pagos de un usuario.

Capa APPLICATION. Depende del puerto `PaymentRepository` (no de SQLAlchemy),
igual que el resto de casos de uso.
"""
from __future__ import annotations

from uuid import UUID

from app.domain.entities.payment import Payment
from app.domain.repositories.payment_repository import PaymentRepository


class ListPaymentHistory:
    def __init__(self, payments: PaymentRepository) -> None:
        self._payments = payments

    def execute(self, user_id: UUID) -> list[Payment]:
        """Pagos del usuario, del más reciente al más antiguo."""
        return self._payments.list_by_user(user_id)
