"""Compare decoded floating-point results independently of their storage format."""

import numpy as np
from numpy.typing import ArrayLike, NDArray


def compare_arrays(
    actual: ArrayLike, expected: ArrayLike, *, atol: float, rtol: float
) -> NDArray[np.bool_]:
    """Return an elementwise mask of results within the given tolerances.

    Callers supply matching shapes and finite, nonnegative tolerances.
    For each finite pair, the check is
    ``abs(actual - expected) <= atol + rtol * abs(expected)``.
    Infinities of the same sign and signed zeros compare equal. NaNs fail.

    Values are converted to float64 before comparison, so error arithmetic
    does not round or overflow in the input's low-precision format. Decode
    packed formats such as FP8 before calling this function.
    """
    actual = np.asarray(actual, dtype=np.float64)
    expected = np.asarray(expected, dtype=np.float64)
    return np.isclose(actual, expected, atol=atol, rtol=rtol)
