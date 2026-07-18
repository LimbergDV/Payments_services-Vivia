"""Test unitario del dominio: acumulación de premium.

Ejemplo de por qué la arquitectura limpia ayuda: probamos la regla de negocio
SIN Stripe, SIN base de datos, SIN FastAPI.
"""
from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from app.domain.entities.premium_access import PremiumAccess


def test_nuevo_usuario_no_es_premium(now):
    access = PremiumAccess(user_id=uuid4())
    assert access.is_active(now) is False


def test_un_pago_da_30_dias(now):
    access = PremiumAccess(user_id=uuid4())
    access.extend(days=30, now=now)
    assert access.is_active(now) is True
    assert access.premium_until == now + timedelta(days=30)


def test_dos_pagos_se_acumulan(now):
    access = PremiumAccess(user_id=uuid4())
    access.extend(days=30, now=now)              # premium hasta +30
    access.extend(days=30, now=now)              # aún vigente -> se acumula a +60
    assert access.premium_until == now + timedelta(days=60)


def test_pago_tras_vencer_cuenta_desde_ahora(now):
    access = PremiumAccess(user_id=uuid4())
    access.extend(days=30, now=now)
    later = now + timedelta(days=40)             # ya venció
    access.extend(days=30, now=later)
    assert access.premium_until == later + timedelta(days=30)
