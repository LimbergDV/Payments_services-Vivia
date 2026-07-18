"""Ruta del webhook de Stripe.

Capa API. NO usa JWT: se autentica por la FIRMA del webhook (header
Stripe-Signature) que valida el StripeGateway.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.api.dependencies import get_handle_stripe_event
from app.application.use_cases.handle_stripe_event import HandleStripeEvent
from app.domain.exceptions import WebhookVerificationError

router = APIRouter(tags=["webhooks"])


@router.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    uc: HandleStripeEvent = Depends(get_handle_stripe_event),
) -> dict:
    payload = await request.body()
    try:
        uc.execute(payload=payload, signature=stripe_signature or "")
    except WebhookVerificationError as exc:
        # Firma inválida -> 400 para que Stripe no lo cuente como entregado ok.
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    # Responder rápido 200: Stripe considera el evento entregado.
    return {"received": True}
