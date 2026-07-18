"""Adaptador que notifica al backend Spring (implementa BackendNotifier).

Capa INFRASTRUCTURE. Opción A: HTTP con REINTENTOS (tenacity) + idempotencia
del lado de Spring. Llama a POST /internal/subscriptions/result con el header
X-Internal-Api-Key, reusando el patrón que el backend ya tiene para sus
webhooks internos (ValidationWebhookController).
"""
from __future__ import annotations

import logging
from datetime import datetime
from uuid import UUID

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.application.ports.backend_notifier import BackendNotifier
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class SpringNotifier(BackendNotifier):
    def __init__(self) -> None:
        self._settings = get_settings()

    @retry(
        retry=retry_if_exception_type(httpx.HTTPError),
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    def notify_premium_updated(self, user_id: UUID, premium_until: datetime) -> None:
        url = f"{self._settings.backend_internal_url}/internal/subscriptions/result"
        headers = {"X-Internal-Api-Key": self._settings.internal_api_key}
        body = {
            "userId": str(user_id),
            "premiumUntil": premium_until.isoformat(),
        }
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=body, headers=headers)
            resp.raise_for_status()
        logger.info("Backend notificado: user=%s premium_until=%s", user_id, premium_until)
