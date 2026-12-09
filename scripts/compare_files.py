"""Compare two files of whitespace-separated hex bytes as little-endian floats."""

import argparse
from pathlib import Path

import numpy as np

from compare_arrays import compare_arrays


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actual", type=Path)
    parser.add_argument("expected", type=Path)
    parser.add_argument("--dtype", choices=("float16", "float32", "float64"), required=True)
    parser.add_argument("--atol", type=float, required=True)
    parser.add_argument("--rtol", type=float, required=True)
    args = parser.parse_args()

    try:
        actual_bytes = bytes.fromhex(args.actual.read_text())
        expected_bytes = bytes.fromhex(args.expected.read_text())
        if not expected_bytes or len(actual_bytes) != len(expected_bytes):
            raise ValueError(
                "Expected equal, nonzero byte counts, "
                f"got {len(actual_bytes)} actual and {len(expected_bytes)} expected"
            )
        dtype = np.dtype(args.dtype).newbyteorder("<")
        actual = np.frombuffer(actual_bytes, dtype=dtype)
        expected = np.frombuffer(expected_bytes, dtype=dtype)
        passed = compare_arrays(actual, expected, atol=args.atol, rtol=args.rtol)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Comparison failed: {error}\n")

    failures = np.flatnonzero(~passed)
    if failures.size:
        print(f"{failures.size}/{passed.size} results failed comparison")
        for index in failures[:10]:
            print(f"  [{index}]: actual={actual[index]!r}, expected={expected[index]!r}")
        return 1
    print(f"All {passed.size} results passed (atol={args.atol}, rtol={args.rtol})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
