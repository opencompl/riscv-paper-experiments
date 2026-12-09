"""Compare two files of whitespace-separated hex bytes as little-endian floats."""

import argparse
from pathlib import Path

import numpy as np

from compare_arrays import compare_arrays


def compare_files(
    actual_path: Path,
    expected_path: Path,
    *,
    dtype: np.dtype[np.float16 | np.float32 | np.float64],
    atol: float,
    rtol: float,
) -> None:
    """Compare little-endian hex-byte files, report results, and exit on mismatch."""
    actual_bytes = bytes.fromhex(actual_path.read_text())
    expected_bytes = bytes.fromhex(expected_path.read_text())
    if not expected_bytes or len(actual_bytes) != len(expected_bytes):
        raise ValueError(
            "Expected equal, nonzero byte counts, "
            f"got {len(actual_bytes)} actual and {len(expected_bytes)} expected"
        )
    dtype = dtype.newbyteorder("<")
    actual = np.frombuffer(actual_bytes, dtype=dtype)
    expected = np.frombuffer(expected_bytes, dtype=dtype)
    passed = compare_arrays(actual, expected, atol=atol, rtol=rtol)

    failures = np.flatnonzero(~passed)
    if failures.size:
        print(f"{failures.size}/{passed.size} results failed comparison")
        for index in failures[:10]:
            print(f"  [{index}]: actual={actual[index]!r}, expected={expected[index]!r}")
        raise SystemExit(1)
    print(f"All {passed.size} results passed (atol={atol}, rtol={rtol})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actual", type=Path)
    parser.add_argument("expected", type=Path)
    parser.add_argument("--dtype", choices=("float16", "float32", "float64"), required=True)
    parser.add_argument("--atol", type=float, required=True)
    parser.add_argument("--rtol", type=float, required=True)
    args = parser.parse_args()
    compare_files(
        args.actual,
        args.expected,
        dtype=np.dtype(args.dtype),
        atol=args.atol,
        rtol=args.rtol,
    )


if __name__ == "__main__":
    main()
