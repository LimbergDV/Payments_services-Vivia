"""Adaptador de Stripe (implementa PaymentGateway).

Capa INFRASTRUCTURE. Aquí vive TODO lo específico de Stripe. Si mañana se usa
Conekta, se crea otro archivo `conekta_gateway.py` que implemente la misma
interfaz y el resto del código no cambia.

⚠️ NOTA PARA QUIEN IMPLEMENTE (Claude Code): los parámetros exactos de la API
de Stripe (sobre todo para OXXO y SPEI/customer_balance) conviene verificarlos
contra la documentación vigente de Stripe. Abajo hay una primera versión
funcional para tarjeta y OXXO, y un TODO para SPEI.
"""
from __future__ import annotations

from uuid import UUID

import stripe

from app.application.ports.payment_gateway import (
    CheckoutResult,
    PaymentGateway,
    WebhookEvent,
)
from app.core.config import get_settings
from app.domain.entities.payment import PaymentMethod
from app.domain.exceptions import InvalidPaymentMethodError, WebhookVerificationError

# Mapea nuestro método de dominio -> payment_method_types de Stripe.
_METHOD_TO_STRIPE = {
    PaymentMethod.CARD: ["card"],
    PaymentMethod.OXXO: ["oxxo"],
    PaymentMethod.SPEI: ["customer_balance"],  # SPEI se modela como bank transfer MXN
}


class StripeGateway(PaymentGateway):
    def __init__(self) -> None:
        self._settings = get_settings()
        stripe.api_key = self._settings.stripe_secret_key

    def create_checkout(
        self,
        user_id: UUID,
        method: PaymentMethod,
        amount_price_id: str,
    ) -> CheckoutResult:
        pm_types = _METHOD_TO_STRIPE.get(method)
        if pm_types is None:
            raise InvalidPaymentMethodError(str(method))

        params: dict = {
            "mode": "payment",
            "payment_method_types": pm_types,
            "line_items": [{"price": amount_price_id, "quantity": 1}],
            "success_url": self._settings.stripe_success_url,
            "cancel_url": self._settings.stripe_cancel_url,
            # Guardamos el user_id para recuperarlo si hiciera falta.
            "metadata": {"user_id": str(user_id)},
        }

        # SPEI (customer_balance) requiere configuración extra de bank transfer.
        if method == PaymentMethod.SPEI:
            # TODO(impl): verificar contra la doc de Stripe. Requiere crear/pasar
            # un Customer y configurar payment_method_options.customer_balance
            # con bank_transfer.type = "mx_bank_transfer" y funding_type.
            params["payment_method_options"] = {
                "customer_balance": {
                    "funding_type": "bank_transfer",
                    "bank_transfer": {"type": "mx_bank_transfer"},
                }
            }

        session = stripe.checkout.Session.create(**params)

        return CheckoutResult(
            checkout_url=session.url,
            stripe_session_id=session.id,
            # Para OXXO/SPEI, la referencia/voucher se obtiene del PaymentIntent
            # cuando esté disponible; Stripe también hospeda la página de pago
            # en `session.url`, que ya muestra el voucher/CLABE al usuario.
            reference=None,
            voucher_url=session.url,
        )

    def verify_and_parse_webhook(self, payload: bytes, signature: str) -> WebhookEvent:
        try:
            event = stripe.Webhook.construct_event(
                payload=payload,
                sig_header=signature,
                secret=self._settings.stripe_webhook_secret,
            )
        except (ValueError, stripe.error.SignatureVerificationError) as exc:
            raise WebhookVerificationError(str(exc)) from exc

        obj = event["data"]["object"]  # la Checkout Session
        return WebhookEvent(
            event_id=event["id"],
            type=event["type"],
            session_id=obj.get("id"),
            payment_intent_id=obj.get("payment_intent"),
            payment_status=obj.get("payment_status"),
        )
