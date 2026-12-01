from __future__ import annotations

from decimal import Decimal


def D(value) -> Decimal:  # noqa: N802 - short helper, reads like a literal in the tests
    """Exact decimal from a JSON number (goes through str to avoid float noise)."""
    return Decimal(str(value))
