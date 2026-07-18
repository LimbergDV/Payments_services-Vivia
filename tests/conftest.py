"""Fixtures compartidas para tests."""
from __future__ import annotations

import pytest


@pytest.fixture
def now():
    from datetime import datetime, timezone
    return datetime(2026, 1, 1, tzinfo=timezone.utc)
