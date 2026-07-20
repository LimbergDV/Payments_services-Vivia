"""Inyección de dependencias (composition root).

Capa API. Aquí se "arman" los casos de uso conectando las implementaciones
concretas (SQLAlchemy, Stripe, Spring) con las interfaces. Es el único lugar
que conoce a todos; el resto del código depende solo de abstracciones.
"""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.application.use_cases.create_payment_checkout import CreatePaymentCheckout
from app.application.use_cases.get_premium_status import GetPremiumStatus
from app.application.use_cases.handle_stripe_event import HandleStripeEvent
from app.application.use_cases.list_payment_history import ListPaymentHistory
from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, decode_token, require_lessor
from app.domain.exceptions import UnauthorizedError
from app.infrastructure.backend.spring_notifier import SpringNotifier
from app.infrastructure.db.session import get_db
from app.infrastructure.db.sql_payment_repository import SqlPaymentRepository
from app.infrastructure.db.sql_premium_access_repository import SqlPremiumAccessRepository
from app.infrastructure.stripe.stripe_gateway import StripeGateway


# --- Autenticación ---
def current_lessor(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token Bearer")
    token = authorization[7:]
    try:
        return require_lessor(decode_token(token))
    except UnauthorizedError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc


# --- Casos de uso ---
def get_create_checkout(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CreatePaymentCheckout:
    return CreatePaymentCheckout(
        gateway=StripeGateway(),
        payments=SqlPaymentRepository(db),
        price_id=settings.stripe_price_id,
        amount=settings.premium_amount,
    )


def get_premium_status_uc(db: Session = Depends(get_db)) -> GetPremiumStatus:
    return GetPremiumStatus(premium=SqlPremiumAccessRepository(db))


def get_payment_history_uc(db: Session = Depends(get_db)) -> ListPaymentHistory:
    return ListPaymentHistory(payments=SqlPaymentRepository(db))


def get_handle_stripe_event(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HandleStripeEvent:
    return HandleStripeEvent(
        gateway=StripeGateway(),
        payments=SqlPaymentRepository(db),
        premium=SqlPremiumAccessRepository(db),
        notifier=SpringNotifier(),
        premium_days=settings.premium_days_per_payment,
    )
