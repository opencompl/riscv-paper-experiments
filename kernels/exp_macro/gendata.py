#!/usr/bin/env python3

import numpy as np
from typing import Iterator

from gendatautils import main, Define, Array, Reference


def exp_data(
    N: int, rmin: float, rmax: float, precision: int
) -> Iterator[Define | Array | Reference]:
    yield Define("N", N)

    # Clamp range to avoid overflow in exp
    rmin = max(rmin, -10.0)
    rmax = min(rmax, 10.0)

    np.random.seed(0)
    x = np.random.uniform(rmin, rmax, N).astype(np.float64)

    # Compute golden reference in float64 then cast down
    g = np.exp(x.astype(np.float64))

    yield Array("X", ("N",), x)
    yield Reference(g)


if __name__ == "__main__":
    main(exp_data)
