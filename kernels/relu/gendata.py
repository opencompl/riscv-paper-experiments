#!/usr/bin/env python3

# usage: `python -m dsum.gendata -p dsum/4x4xf64/params.json`

import numpy as np
from typing import Iterator

from gendatautils import main, Define, Array, Scalar, Reference


def fill_data(
    M: int, N: int, rmin: float, rmax: float, precision: int
) -> Iterator[Define | Array | Scalar | Reference]:
    yield Define("M", M)
    yield Define("N", N)

    t = {64: np.float64, 32: np.float32}[precision]

    m = M
    n = N
    np.random.seed(0)
    x = np.random.uniform(rmin, rmax, (m, n)).astype(t)
    y = np.fmax(x, 0)

    yield Array("X", ("M", "N"), x)
    yield Reference(y)


if __name__ == "__main__":
    main(fill_data)
