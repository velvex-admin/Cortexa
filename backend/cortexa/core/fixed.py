"""Numbers that look like chance and are not: they follow from names alone, so the same thing always comes out the same (D-108)."""

from __future__ import annotations

import hashlib
import math
from typing import Any


def share(*names: Any) -> float:
    """A number between 0 and 1 that belongs to these names for ever."""
    h = hashlib.sha256("|".join(str(n) for n in names).encode()).digest()
    return (int.from_bytes(h[:8], "big") + 0.5) / 2**64


def scatter(*names: Any) -> float:
    """The same, spread like the errors of a workshop: mostly near 0, never beyond two steps."""
    u, v = share(*names, "a"), share(*names, "b")
    return max(-2.0, min(2.0, math.sqrt(-2 * math.log(u)) * math.cos(2 * math.pi * v)))
