"""Configuración del servicio, cargada desde variables de entorno / .env.

Capa CORE (transversal). Usa pydantic-settings: valida y tipa la config.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Base de datos propia
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/vivia_payments"

    # Stripe (modo Test)
    stripe_secret_key: str = "sk_test_xxx"
    stripe_webhook_secret: str = "whsec_xxx"
    stripe_price_id: str = "price_xxx_ONE_TIME_250mxn"
    stripe_success_url: str = "viviaapp://premium/success"
    stripe_cancel_url: str = "viviaapp://premium/cancel"
    premium_days_per_payment: int = 30
    premium_amount: float = 250.0
    oxxo_expires_after_days: int = 3  # vida del voucher OXXO (Stripe permite 1-7)

    # JWT (mismo secreto y algoritmo que el backend Spring)
    jwt_secret: str = "UnaClaveSecretaMuyLargaYSeguraParaQueHMACFuncioneCorrectamente123456"
    jwt_algorithm: str = "HS512"

    # Integración con el backend Spring
    backend_internal_url: str = "http://localhost:8080"
    internal_api_key: str = "change-me-in-production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
