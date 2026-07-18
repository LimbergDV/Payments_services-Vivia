"""Excepciones de dominio (independientes de HTTP/framework)."""


class DomainError(Exception):
    """Base de los errores de negocio."""


class InvalidPaymentMethodError(DomainError):
    pass


class PaymentNotFoundError(DomainError):
    pass


class WebhookVerificationError(DomainError):
    """La firma del webhook de Stripe no es válida."""


class UnauthorizedError(DomainError):
    """Token ausente/inválido o rol incorrecto."""
