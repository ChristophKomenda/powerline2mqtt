"""Internal numeric validation without circular imports."""

import math


def finite_positive(value):
    if type(value) not in (int, float):
        return None

    try:
        result = float(value)
    except (OverflowError, ValueError):
        return None

    if math.isfinite(result) and result > 0:
        return result

    return None
