"""Implementación SQLAlchemy del PremiumAccessRepository.

Capa INFRASTRUCTURE. Traduce entre la entidad de dominio PremiumAccess y el
modelo ORM PremiumAccessModel.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.entities.premium_access import PremiumAccess
from app.domain.repositories.premium_access_repository import PremiumAccessRepository
from app.infrastructure.db.models import PremiumAccessModel


class SqlPremiumAccessRepository(PremiumAccessRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, user_id: UUID) -> PremiumAccess | None:
        row = self._db.get(PremiumAccessModel, str(user_id))
        if row is None:
            return None
        return PremiumAccess(user_id=UUID(row.user_id), premium_until=row.premium_until)

    def save(self, access: PremiumAccess) -> None:
        row = self._db.get(PremiumAccessModel, str(access.user_id))
        if row is None:
            row = PremiumAccessModel(user_id=str(access.user_id))
            self._db.add(row)
        row.premium_until = access.premium_until
        self._db.commit()
