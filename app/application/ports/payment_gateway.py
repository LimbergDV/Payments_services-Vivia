"""Puerto de la pasarela de pago.

Capa APPLICATION. Abstrae "algo que cobra". Hoy lo implementa Stripe
(infrastructure/stripe/stripe_gateway.py). Si mañana el profe pide Conekta,
se escribe otro adaptador que cumpla ESTA interfaz y nada más cambia.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from app.domain.entities.payment import PaymentMethod


@dataclass
class CheckoutRequest:
    """Datos para crear un checkout (se agrupan para no pasar N parámetros)."""
    user_id: UUID
    method: PaymentMethod
    price_id: str
    customer_email: str | None = None  # requerido por OXXO; opcional para tarjeta


@dataclass
class CheckoutResult:
    """Lo que devuelve la pasarela al crear un checkout."""
    checkout_url: str
    stripe_session_id: str
    reference: str | None = None      # voucher OXXO / referencia SPEI (si aplica)
    voucher_url: str | None = None


@dataclass
class WebhookEvent:
    """Representación neutral de un evento de la pasarela (ya verificado)."""
    event_id: str
    type: str                          # p.ej. "checkout.session.completed"
    session_id: str | None
    payment_intent_id: str | None
    payment_status: str | None         # "paid", "unpaid", ...
    reference: str | None = None
    voucher_url: str | None = None


class PaymentGateway(ABC):
    @abstractmethod
    def create_checkout(self, request: CheckoutRequest) -> CheckoutResult:
        """Crea una sesión de pago (mode=payment) para el método dado."""
        ...

    @abstractmethod
    def verify_and_parse_webhook(self, payload: bytes, signature: str) -> WebhookEvent:
        """Verifica la firma y devuelve un WebhookEvent neutral.

        Lanza WebhookVerificationError si la firma no es válida.
        """
        ...
