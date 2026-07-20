"""Caso de uso: crear un checkout de pago para el método elegido.

Capa APPLICATION. Orquesta dominio + puertos. NO conoce FastAPI ni Stripe
directamente (solo las interfaces).
"""
from __future__ import annotations

from uuid import UUID

from app.application.ports.payment_gateway import (
    CheckoutRequest,
    CheckoutResult,
    PaymentGateway,
)
from app.domain.entities.payment import Payment, PaymentMethod, PaymentStatus
from app.domain.repositories.payment_repository import PaymentRepository


class CreatePaymentCheckout:
    def __init__(
        self,
        gateway: PaymentGateway,
        payments: PaymentRepository,
        price_id: str,
        amount: float,
    ) -> None:
        self._gateway = gateway
        self._payments = payments
        self._price_id = price_id
        self._amount = amount

    def execute(
        self, user_id: UUID, method: PaymentMethod, customer_email: str | None = None
    ) -> CheckoutResult:
        # 1. Crear la sesión de checkout en la pasarela.
        result = self._gateway.create_checkout(
            CheckoutRequest(
                user_id=user_id,
                method=method,
                price_id=self._price_id,
                customer_email=customer_email,
            )
        )

        # 2. Registrar el pago como PENDING (para card se confirmará casi al
        #    instante por webhook; para OXXO/SPEI queda pendiente hasta que
        #    entre el dinero).
        payment = Payment(
            user_id=user_id,
            method=method,
            amount=self._amount,
            status=PaymentStatus.PENDING,
            stripe_session_id=result.stripe_session_id,
            reference=result.reference,
            voucher_url=result.voucher_url,
        )
        self._payments.save(payment)

        return result
