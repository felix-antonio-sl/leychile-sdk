"""Fixtures compartidos para tests."""

from pathlib import Path

import pytest


@pytest.fixture
def sample_xml() -> str:
    """XML de ejemplo de la Ley 19628 (Protección Vida Privada)."""
    path = Path(__file__).parent / "fixtures" / "sample_norm_141599.xml"
    return path.read_text(encoding="utf-8")
