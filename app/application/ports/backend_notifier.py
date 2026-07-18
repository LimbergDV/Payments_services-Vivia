"""Puerto para avisarle al backend Spring que un usuario cambió su premium.

Capa APPLICATION. Lo implementa infrastructure/backend/spring_notifier.py
(httpx + tenacity contra POST /internal/subscriptions/result).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID


class BackendNotifier(ABC):
    @abstractmethod
    def notify_premium_updated(self, user_id: UUID, premium_until: datetime) -> None:
        """Notifica al backend el nuevo `premium_until` del usuario.

        Debe ser resiliente (reintentos con backoff). Idempotente del lado
        de Spring (UPSERT por user_id).
        """
        ...
