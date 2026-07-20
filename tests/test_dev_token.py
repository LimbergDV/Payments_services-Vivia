"""El JWT de desarrollo debe ser válido para la capa de seguridad."""
from __future__ import annotations

from scripts.dev_token import EXAMPLE_ROLE, EXAMPLE_USER_ID, build_dev_token

from app.core.security import decode_token, require_lessor


def test_token_de_dev_decodifica_como_lessor():
    user = decode_token(build_dev_token())
    assert str(user.user_id) == EXAMPLE_USER_ID
    assert user.role == EXAMPLE_ROLE
    # No lanza: el rol es LESSOR.
    require_lessor(user)
