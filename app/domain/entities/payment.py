"""Entidad de dominio: un pago (por cualquiera de los tres métodos).

Capa DOMAIN — puro Python.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4


class PaymentMethod(str, Enum):
    CARD = "card"     # tarjeta (instantáneo)
    OXXO = "oxxo"     # efectivo en OXXO (voucher con referencia, asíncrono)
    SPEI = "spei"     # transferencia SPEI (CLABE con referencia, asíncrono)


class PaymentStatus(str, Enum):
    PENDING = "pending"      # voucher/CLABE generado, esperando el dinero (OXXO/SPEI)
    SUCCEEDED = "succeeded"  # pago confirmado -> otorga premium
    FAILED = "failed"        # el pago falló
    EXPIRED = "expired"      # el voucher/CLABE venció sin pago


@dataclass
class Payment:
    user_id: UUID
    method: PaymentMethod
    amount: float
    status: PaymentStatus = PaymentStatus.PENDING
    id: UUID = field(default_factory=uuid4)
    stripe_session_id: str | None = None
    stripe_payment_intent_id: str | None = None
    reference: str | None = None       # clave del voucher OXXO o referencia/CLABE SPEI
    voucher_url: str | None = None     # comprobante hospedado por Stripe
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    paid_at: datetime | None = None

    def mark_succeeded(self, now: datetime | None = None) -> None:
        self.status = PaymentStatus.SUCCEEDED
        self.paid_at = now or datetime.now(timezone.utc)
