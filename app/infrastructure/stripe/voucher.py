"""Extrae la referencia y la URL de instrucciones desde el `next_action` de un
PaymentIntent, sea voucher OXXO o transferencia SPEI.

Capa INFRASTRUCTURE (detalle de Stripe). Funciones puras sobre dicts planos
(el gateway ya convierte el StripeObject con .to_dict()), fáciles de testear.
"""
from __future__ import annotations


def extract_voucher(next_action: dict) -> tuple[str | None, str | None]:
    """Devuelve (referencia, url) según el método. Vacío si no aplica."""
    oxxo = next_action.get("oxxo_display_details")
    if oxxo:
        return oxxo.get("number"), oxxo.get("hosted_voucher_url")
    spei = next_action.get("display_bank_transfer_instructions")
    if spei:
        return _spei_clabe(spei), spei.get("hosted_instructions_url")
    return None, None


def _spei_clabe(instructions: dict) -> str | None:
    """La CLABE de la transferencia SPEI (o la referencia como respaldo)."""
    for address in instructions.get("financial_addresses") or []:
        clabe = (address.get("spei") or {}).get("clabe")
        if clabe:
            return clabe
    return instructions.get("reference")
