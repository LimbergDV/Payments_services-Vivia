"""Implementación SQLAlchemy del PaymentRepository (+ idempotencia).

Capa INFRASTRUCTURE.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.payment import Payment, PaymentMethod, PaymentStatus
from app.domain.repositories.payment_repository import PaymentRepository
from app.infrastructure.db.models import PaymentModel, ProcessedEventModel


def _to_entity(row: PaymentModel) -> Payment:
    return Payment(
        id=UUID(row.id),
        user_id=UUID(row.user_id),
        method=PaymentMethod(row.method),
        amount=float(row.amount),
        status=PaymentStatus(row.status),
        stripe_session_id=row.stripe_session_id,
        stripe_payment_intent_id=row.stripe_payment_intent_id,
        reference=row.reference,
        voucher_url=row.voucher_url,
        created_at=row.created_at,
        paid_at=row.paid_at,
    )


class SqlPaymentRepository(PaymentRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def save(self, payment: Payment) -> None:
        row = self._db.get(PaymentModel, str(payment.id))
        if row is None:
            row = PaymentModel(id=str(payment.id))
            self._db.add(row)
        row.user_id = str(payment.user_id)
        row.stripe_session_id = payment.stripe_session_id
        row.stripe_payment_intent_id = payment.stripe_payment_intent_id
        row.method = payment.method.value
        row.status = payment.status.value
        row.amount = payment.amount
        row.reference = payment.reference
        row.voucher_url = payment.voucher_url
        row.paid_at = payment.paid_at
        self._db.commit()

    def get_by_session_id(self, stripe_session_id: str) -> Payment | None:
        row = (
            self._db.query(PaymentModel)
            .filter(PaymentModel.stripe_session_id == stripe_session_id)
            .one_or_none()
        )
        return _to_entity(row) if row else None

    def list_by_user(self, user_id: UUID) -> list[Payment]:
        rows = (
            self._db.query(PaymentModel)
            .filter(PaymentModel.user_id == str(user_id))
            .order_by(PaymentModel.created_at.desc())
            .all()
        )
        return [_to_entity(r) for r in rows]

    def mark_event_processed(self, event_id: str) -> bool:
        """Inserta el event_id; si ya existía (duplicado) devuelve False."""
        self._db.add(ProcessedEventModel(event_id=event_id))
        try:
            self._db.commit()
            return True
        except IntegrityError:
            self._db.rollback()
            return False
