"""Rutas de pagos y estado premium.

Capa API.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    current_lessor,
    get_create_checkout,
    get_payment_history_uc,
    get_premium_status_uc,
)
from app.api.schemas.payment_schemas import (
    CreateCheckoutRequest,
    CreateCheckoutResponse,
    PaymentItem,
    PremiumStatusResponse,
)
from app.application.use_cases.create_payment_checkout import CreatePaymentCheckout
from app.application.use_cases.get_premium_status import GetPremiumStatus
from app.application.use_cases.list_payment_history import ListPaymentHistory
from app.core.security import AuthenticatedUser

router = APIRouter(tags=["payments"])


@router.post("/payments/checkout", response_model=CreateCheckoutResponse)
def create_checkout(
    body: CreateCheckoutRequest,
    user: AuthenticatedUser = Depends(current_lessor),
    uc: CreatePaymentCheckout = Depends(get_create_checkout),
) -> CreateCheckoutResponse:
    result = uc.execute(
        user_id=user.user_id, method=body.method, customer_email=user.subject
    )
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


@router.get("/payments/history", response_model=list[PaymentItem])
def payments_history(
    user: AuthenticatedUser = Depends(current_lessor),
    uc: ListPaymentHistory = Depends(get_payment_history_uc),
) -> list[PaymentItem]:
    return [_to_item(p) for p in uc.execute(user.user_id)]


def _to_item(p) -> PaymentItem:
    return PaymentItem(
        method=p.method,
        status=p.status.value,
        amount=p.amount,
        reference=p.reference,
        created_at=p.created_at,
    )
