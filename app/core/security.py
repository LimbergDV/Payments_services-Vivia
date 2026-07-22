"""Validación del JWT emitido por el backend Spring.

Capa CORE. El backend firma con HS512 y un secreto compartido. El token trae
los claims: `sub` (email), `role` (ROLE_LESSOR / ROLE_LESSEE) y `userId` (UUID).
Aquí solo lo VALIDAMOS y extraemos esos datos; no emitimos tokens.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import jwt

from app.core.config import get_settings
from app.domain.exceptions import UnauthorizedError

ROLE_LESSOR = "ROLE_LESSOR"


@dataclass
class AuthenticatedUser:
    user_id: UUID
    role: str
    subject: str


def decode_token(token: str) -> AuthenticatedUser:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:  # firma inválida, expirado, malformado...
        raise UnauthorizedError(f"Token inválido: {exc}") from exc

    user_id_raw = payload.get("userId")
    if not user_id_raw:
        raise UnauthorizedError("El token no contiene userId")

    return AuthenticatedUser(
        user_id=UUID(str(user_id_raw)),
        role=payload.get("role", ""),
        subject=payload.get("sub", ""),
    )


def require_lessor(user: AuthenticatedUser) -> AuthenticatedUser:
    """Solo los arrendadores (LESSOR) pagan premium."""
    if user.role != ROLE_LESSOR:
        raise UnauthorizedError("Se requiere rol LESSOR")
    return user
