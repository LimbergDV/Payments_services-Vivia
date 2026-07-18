"""Punto de entrada de la aplicación FastAPI.

Corre con:  uvicorn app.main:app --reload --port 8010
"""
from __future__ import annotations

from fastapi import FastAPI

from app.api.routers import payments, webhooks
from app.core.logging import setup_logging

setup_logging()

app = FastAPI(
    title="Vivía Payments Service",
    description="Microservicio de pagos con Stripe (tarjeta, OXXO, SPEI) para funciones premium.",
    version="0.1.0",
)

app.include_router(payments.router)
app.include_router(webhooks.router)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}
