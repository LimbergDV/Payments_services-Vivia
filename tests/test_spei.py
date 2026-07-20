"""Tests del flujo SPEI (transferencia, asíncrono): params, CLABE y extracción.

El pipeline de eventos (completed -> guarda referencia; async_succeeded ->
premium) es el MISMO que OXXO, ya cubierto en test_oxxo.py.
"""
from __future__ import annotations

from uuid import uuid4

import stripe

from app.application.ports.payment_gateway import CheckoutRequest
from app.domain.entities.payment import PaymentMethod
from app.infrastructure.stripe.stripe_gateway import StripeGateway
from app.infrastructure.stripe.voucher import extract_voucher


def test_extract_voucher_saca_clabe_de_spei():
    next_action = {
        "display_bank_transfer_instructions": {
            "hosted_instructions_url": "https://payments.stripe.test/spei/abc",
            "reference": "REF123",
            "financial_addresses": [
                {"type": "spei", "spei": {"clabe": "646180111812345678", "bank_name": "STP"}}
            ],
        }
    }
    clabe, url = extract_voucher(next_action)
    assert clabe == "646180111812345678"
    assert url == "https://payments.stripe.test/spei/abc"


def test_extract_voucher_spei_sin_clabe_usa_reference():
    next_action = {
        "display_bank_transfer_instructions": {
            "reference": "REF999",
            "hosted_instructions_url": "https://x",
            "financial_addresses": [],
        }
    }
    reference, _ = extract_voucher(next_action)
    assert reference == "REF999"


class _FakeCustomer:
    id = "cus_test_1"


class _FakeSession:
    url = "https://checkout.stripe.test/cs_spei"
    id = "cs_spei"


def test_create_checkout_spei_crea_customer_y_customer_balance(monkeypatch):
    captured: dict = {}
    monkeypatch.setattr(stripe.Customer, "create", lambda **kw: _FakeCustomer())
    monkeypatch.setattr(
        stripe.checkout.Session, "create",
        lambda **kw: (captured.update(kw), _FakeSession())[1],
    )
    req = CheckoutRequest(
        user_id=uuid4(), method=PaymentMethod.SPEI, price_id="price_1",
        customer_email="cliente@vivia-test.mx",
    )
    StripeGateway().create_checkout(req)

    assert captured["customer"] == "cus_test_1"
    assert "customer_email" not in captured  # se movió al Customer
    cb = captured["payment_method_options"]["customer_balance"]
    assert cb["funding_type"] == "bank_transfer"
    assert cb["bank_transfer"]["type"] == "mx_bank_transfer"
    assert captured["currency"] == "mxn"
