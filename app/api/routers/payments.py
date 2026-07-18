"""Rutas de pagos y estado premium.

Capa API.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    current_lessor,
    get_create_checkout,
    get_premium_status_uc,
)
from app.api.schemas.payment_schemas import (
    CreateCheckoutRequest,
    CreateCheckoutResponse,
    PremiumStatusResponse,
)
from app.application.use_cases.create_payment_checkout import CreatePaymentCheckout
from app.application.use_cases.get_premium_status import GetPremiumStatus
from app.core.security import AuthenticatedUser

router = APIRouter(tags=["payments"])


@router.post("/payments/checkout", response_model=CreateCheckoutResponse)
def create_checkout(
    body: CreateCheckoutRequest,
    user: AuthenticatedUser = Depends(current_lessor),
    uc: CreatePaymentCheckout = Depends(get_create_checkout),
) -> CreateCheckoutResponse:
    result = uc.execute(user_id=user.user_id, method=body.method)
    return CreateCheckoutResponse(
        checkout_url=result.checkout_url,
        reference=result.reference,
        voucher_url=result.voucher_url,
    )


@router.get("/premium/me", response_model=PremiumStatusResponse)
def premium_me(
    user: AuthenticatedUser = Depends(current_lessor),
    uc: GetPremiumStatus = Depends(get_premium_status_uc),
) -> PremiumStatusResponse:
    status = uc.execute(user.user_id)
    return PremiumStatusResponse(active=status.active, premium_until=status.premium_until)
