"""Entidad de dominio: el acceso premium de un usuario.

Capa DOMAIN — puro Python, sin dependencias de FastAPI, SQLAlchemy ni Stripe.
Aquí viven las REGLAS DE NEGOCIO, no la infraestructura.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID


@dataclass
class PremiumAccess:
    """Hasta cuándo un lessor tiene premium.

    Regla central del modelo: cada pago exitoso SUMA `days` a `premium_until`.
    El usuario es premium mientras `premium_until` esté en el futuro.
    """

    user_id: UUID
    premium_until: datetime | None = None

    def is_active(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        return self.premium_until is not None and self.premium_until > now

    def extend(self, days: int, now: datetime | None = None) -> None:
        """Suma `days` de premium.

        Si el usuario todavía tiene premium vigente, se acumula sobre la fecha
        futura; si ya venció (o nunca tuvo), se cuenta desde ahora.
        """
        now = now or datetime.now(timezone.utc)
        base = self.premium_until if (self.premium_until and self.premium_until > now) else now
        self.premium_until = base + timedelta(days=days)
