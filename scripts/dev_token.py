"""Genera un JWT de PRUEBA firmado con el mismo secreto/algoritmo del backend.

Solo para desarrollo local: reproduce los claims que emite el backend Spring
(`sub`, `role`, `userId`) para poder probar los endpoints protegidos por JWT
sin depender del backend real.

Uso (con el venv activo, desde la raíz del repo):

    python scripts/dev_token.py

Copia el token y en Swagger (`/docs`) pulsa "Authorize" y pega:  Bearer <token>
O con curl:  -H "Authorization: Bearer <token>"
"""
from __future__ import annotations

import sys
from pathlib import Path

# Permite correr el script directo (`python scripts/dev_token.py`) añadiendo la
# raíz del repo al path para poder importar `app`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jwt  # noqa: E402

from app.core.config import get_settings  # noqa: E402

# Datos de ejemplo (mismos claims que el JWT del backend Spring).
EXAMPLE_EMAIL = "lessor.demo@vivia.mx"
EXAMPLE_USER_ID = "11111111-1111-1111-1111-111111111111"
EXAMPLE_ROLE = "ROLE_LESSOR"


def build_dev_token(user_id: str = EXAMPLE_USER_ID, email: str = EXAMPLE_EMAIL) -> str:
    """Firma un JWT de prueba con el JWT_SECRET/algoritmo del .env.

    `email` va en el claim `sub`; sirve para inyectar los emails mágicos de test
    de Stripe (succeed_immediately@... / expire_immediately@...) en OXXO.
    """
    settings = get_settings()
    payload = {"sub": email, "role": EXAMPLE_ROLE, "userId": user_id}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def main() -> None:
    # La etiqueta va a stderr para que stdout quede solo con el token (pipe-friendly).
    print(f"JWT de desarrollo ({EXAMPLE_ROLE}, userId={EXAMPLE_USER_ID}):", file=sys.stderr)
    print(build_dev_token())


if __name__ == "__main__":
    main()
