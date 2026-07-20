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

import logging
from uuid import UUID

import stripe

from app.application.ports.payment_gateway import (
    CheckoutRequest,
    CheckoutResult,
    PaymentGateway,
    WebhookEvent,
)
from app.core.config import get_settings
from app.domain.entities.payment import PaymentMethod
from app.domain.exceptions import InvalidPaymentMethodError, WebhookVerificationError
from app.infrastructure.stripe.voucher import extract_voucher

logger = logging.getLogger(__name__)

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

    def create_checkout(self, request: CheckoutRequest) -> CheckoutResult:
        method = request.method
        pm_types = _METHOD_TO_STRIPE.get(method)
        if pm_types is None:
            raise InvalidPaymentMethodError(str(method))

        params: dict = {
            "mode": "payment",
            "payment_method_types": pm_types,
            "line_items": [{"price": request.price_id, "quantity": 1}],
            "success_url": self._settings.stripe_success_url,
            "cancel_url": self._settings.stripe_cancel_url,
            # Guardamos el user_id para recuperarlo si hiciera falta.
            "metadata": {"user_id": str(request.user_id)},
        }
        if request.customer_email:
            params["customer_email"] = request.customer_email

        # OXXO exige email del cliente (para enviarle el voucher) y permite
        # configurar los días de expiración del voucher (1-7).
        if method == PaymentMethod.OXXO:
            params["payment_method_options"] = {
                "oxxo": {"expires_after_days": self._settings.oxxo_expires_after_days}
            }

        # SPEI (customer_balance) EXIGE un Customer y la config de bank transfer.
        if method == PaymentMethod.SPEI:
            self._configure_spei(params)

        session = stripe.checkout.Session.create(**params)
        return self._build_result(session)

    def _configure_spei(self, params: dict) -> None:
        # customer_balance requiere un Customer; no puede coexistir con
        # customer_email, así que lo movemos al Customer que creamos.
        customer = stripe.Customer.create(email=params.pop("customer_email", None))
        params["customer"] = customer.id
        params["payment_method_options"] = {
            "customer_balance": {
                "funding_type": "bank_transfer",
                "bank_transfer": {"type": "mx_bank_transfer"},
            }
        }
        params["currency"] = "mxn"

    def _build_result(self, session) -> CheckoutResult:
        # La referencia/CLABE se obtiene luego del PaymentIntent (webhook). La
        # página hospedada por Stripe (session.url) ya muestra voucher/CLABE.
        return CheckoutResult(
            checkout_url=session.url,
            stripe_session_id=session.id,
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

        # `data.object` es un StripeObject (no es un dict): usamos su .to_dict()
        # para tener un dict plano y poder usar .get() sin que su __getattr__
        # intercepte el atributo "get".
        obj = event["data"]["object"].to_dict()
        reference, voucher_url = self._extract_voucher(obj)
        return WebhookEvent(
            event_id=event["id"],
            type=event["type"],
            session_id=obj.get("id"),
            payment_intent_id=obj.get("payment_intent"),
            payment_status=obj.get("payment_status"),
            reference=reference,
            voucher_url=voucher_url,
        )

    def _extract_voucher(self, session: dict) -> tuple[str | None, str | None]:
        """Referencia/CLABE y URL desde el PaymentIntent (OXXO o SPEI)."""
        pi_id = session.get("payment_intent")
        if not pi_id or session.get("payment_status") == "paid":
            return None, None
        try:
            pi = stripe.PaymentIntent.retrieve(pi_id).to_dict()
            return extract_voucher(pi.get("next_action") or {})
        except Exception:  # noqa: BLE001 - si falla, seguimos sin referencia
            logger.warning("No se pudo extraer el voucher del PI %s", pi_id, exc_info=True)
            return None, None
