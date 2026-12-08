import unittest

import numpy as np

from scripts.compare_arrays import compare_arrays


class CompareArraysTest(unittest.TestCase):
    def test_absolute_boundary_and_zero_reference(self):
        actual = np.array([[0.125, -0.125], [0.126, -0.126]])
        mask = compare_arrays(actual, np.zeros((2, 2)), atol=0.125, rtol=0)
        np.testing.assert_array_equal(mask, [[True, True], [False, False]])

    def test_relative_boundary_uses_expected_value(self):
        np.testing.assert_array_equal(
            compare_arrays([9, 8.99, -9, -8.99], [10, 10, -10, -10], atol=0, rtol=0.1),
            [True, False, True, False],
        )
        self.assertFalse(compare_arrays([10], [9], atol=0, rtol=0.1).all())

    def test_tolerances_are_added(self):
        np.testing.assert_array_equal(
            compare_arrays([1.375, 1.376], [1, 1], atol=0.125, rtol=0.25),
            [True, False],
        )

    def test_nonfinite_values_fail_and_signed_zeros_match(self):
        np.testing.assert_array_equal(
            compare_arrays(
                [np.nan, np.inf, -np.inf, 1, np.inf, -0.0],
                [np.nan, np.inf, -np.inf, np.nan, 1, 0.0],
                atol=0,
                rtol=0,
            ),
            [False, False, False, False, False, True],
        )

    def test_promotes_before_subtracting(self):
        # Subtracting these in float16 overflows; the real difference is 131008.
        self.assertTrue(
            compare_arrays(
                np.array([65504], dtype=np.float16),
                np.array([-65504], dtype=np.float16),
                atol=131008,
                rtol=0,
            ).all()
        )
        for dtype in (np.float16, np.float32, np.float64):
            with self.subTest(dtype=dtype):
                np.testing.assert_array_equal(
                    compare_arrays(
                        np.array([1, 1.25], dtype=dtype), [1, 1], atol=0, rtol=0
                    ),
                    [True, False],
                )

    def test_rejects_broadcasting_and_invalid_tolerances(self):
        with self.assertRaisesRegex(ValueError, "Shape mismatch"):
            compare_arrays([[1], [2]], [1, 2], atol=0, rtol=0)
        for invalid in (-1, np.nan, np.inf):
            for kwargs in ({"atol": invalid, "rtol": 0}, {"atol": 0, "rtol": invalid}):
                with self.subTest(**kwargs), self.assertRaises(ValueError):
                    compare_arrays([1], [1], **kwargs)


if __name__ == "__main__":
    unittest.main()
