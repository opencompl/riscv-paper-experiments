"""Compare decoded floating-point results independently of their storage format."""

import math

import numpy as np
from numpy.typing import ArrayLike, NDArray


def compare_arrays(
    actual: ArrayLike, expected: ArrayLike, *, atol: float, rtol: float
) -> NDArray[np.bool_]:
    """Return an elementwise mask of finite results within the given tolerances.

    Shapes must match exactly. For each pair, the check is
    ``abs(actual - expected) <= atol + rtol * abs(expected)``.
    Both tolerances must be finite and nonnegative. NaNs and infinities fail,
    including matching infinities. Signed zeros compare equal.

    Values are converted to float64 before comparison, so error arithmetic
    does not round or overflow in the input's low-precision format. Decode
    packed formats such as FP8 before calling this function.
    """
    if not all(math.isfinite(t) and t >= 0 for t in (atol, rtol)):
        raise ValueError("Tolerances must be finite and nonnegative")
    actual = np.asarray(actual, dtype=np.float64)
    expected = np.asarray(expected, dtype=np.float64)
    if actual.shape != expected.shape:
        raise ValueError(f"Shape mismatch: {actual.shape} != {expected.shape}")
    return (
        np.isfinite(actual)
        & np.isfinite(expected)
        & np.isclose(actual, expected, atol=atol, rtol=rtol, equal_nan=False)
    )
