"""DTOs (Pydantic) de entrada/salida de la API.

Capa API. Son distintos de las entidades de dominio: aquí viven las formas
JSON que entran y salen por HTTP.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.domain.entities.payment import PaymentMethod


class CreateCheckoutRequest(BaseModel):
    method: PaymentMethod


class CreateCheckoutResponse(BaseModel):
    checkout_url: str
    reference: str | None = None
    voucher_url: str | None = None


class PremiumStatusResponse(BaseModel):
    active: bool
    premium_until: datetime | None = None


class PaymentItem(BaseModel):
    method: PaymentMethod
    status: str
    amount: float
    reference: str | None = None
    created_at: datetime
