"""Caso de uso: consultar el estado premium de un usuario."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.repositories.premium_access_repository import PremiumAccessRepository


@dataclass
class PremiumStatus:
    active: bool
    premium_until: datetime | None


class GetPremiumStatus:
    def __init__(self, premium: PremiumAccessRepository) -> None:
        self._premium = premium

    def execute(self, user_id: UUID) -> PremiumStatus:
        access = self._premium.get(user_id)
        if access is None:
            return PremiumStatus(active=False, premium_until=None)
        return PremiumStatus(active=access.is_active(), premium_until=access.premium_until)
