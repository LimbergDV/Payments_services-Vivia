"""Tests de la API protegida por JWT (sin Stripe, sin BD real).

Las dependencias que tocan la BD se sustituyen por fakes en memoria; así el
test verifica el candado JWT y el mapeo de DTOs, no la infraestructura.
"""
from __future__ import annotations

from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from scripts.dev_token import EXAMPLE_USER_ID, build_dev_token

from app.api.dependencies import get_payment_history_uc, get_premium_status_uc
from app.application.use_cases.get_premium_status import GetPremiumStatus
from app.application.use_cases.list_payment_history import ListPaymentHistory
from app.domain.entities.payment import Payment, PaymentMethod, PaymentStatus
from app.main import app
from tests.fakes import FakePaymentRepo, FakePremiumRepo

AUTH = {"Authorization": f"Bearer {build_dev_token()}"}


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_premium_me_sin_token_devuelve_401(client):
    assert client.get("/premium/me").status_code == 401


def test_premium_me_con_token_devuelve_200_inactivo(client):
    app.dependency_overrides[get_premium_status_uc] = lambda: GetPremiumStatus(FakePremiumRepo())
    resp = client.get("/premium/me", headers=AUTH)
    assert resp.status_code == 200
    assert resp.json() == {"active": False, "premium_until": None}


def test_history_sin_token_devuelve_401(client):
    assert client.get("/payments/history").status_code == 401


def test_history_con_token_devuelve_los_pagos_del_usuario(client):
    pago = Payment(
        user_id=UUID(EXAMPLE_USER_ID),
        method=PaymentMethod.OXXO,
        amount=250.0,
        status=PaymentStatus.PENDING,
        reference="93000012345",
    )
    repo = FakePaymentRepo([pago])
    app.dependency_overrides[get_payment_history_uc] = lambda: ListPaymentHistory(repo)
    resp = client.get("/payments/history", headers=AUTH)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["method"] == "oxxo"
    assert body[0]["status"] == "pending"
    assert body[0]["reference"] == "93000012345"
