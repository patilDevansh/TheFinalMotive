"""Human-readable attributes supported by the mock store's catalog names.

The mock generator builds names as '<descriptor> <product type> [number]'.
We only extract the type. The catalog contains no trustworthy material,
color, size, or use-case fields, so those claims cannot be made.
"""

from __future__ import annotations

import re


def mock_product_type(name: str) -> str | None:
    parts = name.split(maxsplit=1)
    if len(parts) != 2:
        return None
    product_type = re.sub(r"\s+\d+$", "", parts[1]).strip()
    return product_type or None
