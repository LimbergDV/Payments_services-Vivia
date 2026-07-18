"""Puerto (interfaz) del repositorio de acceso premium.

Capa DOMAIN. Define QUÉ se puede hacer, no CÓMO. La implementación concreta
(SQLAlchemy) vive en infrastructure. Los casos de uso dependen de esta
abstracción (principio de Inversión de Dependencias).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.premium_access import PremiumAccess


class PremiumAccessRepository(ABC):
    @abstractmethod
    def get(self, user_id: UUID) -> PremiumAccess | None:
        ...

    @abstractmethod
    def save(self, access: PremiumAccess) -> None:
        """Crea o actualiza (upsert) el acceso premium del usuario."""
        ...
