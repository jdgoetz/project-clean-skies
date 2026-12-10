"""Regression cases for runs that start, break and resume along a path."""

import unittest
import numpy as np
from plume_stretches.features import longest_run
from plume_stretches.fit import balanced_indices


class LongestRunTest(unittest.TestCase):
    def test_only_consecutive_intervals_count(self):
        broken = [96, 96, 94, 100, 100, 100, 94, 95, 95, 95, 95, 94]
        samples = np.column_stack([broken, [100] * 12, [94] * 12])
        np.testing.assert_array_equal(longest_run(samples, 95), [40, 120, 0])
        np.testing.assert_array_equal(longest_run(samples, 100), [30, 120, 0])


class SamplingTest(unittest.TestCase):
    def test_balanced_sampling_uses_only_observed_training_rows(self):
        labels = np.array([False, True, False, False, False, True, False])
        indices = balanced_indices(labels, 42)
        self.assertEqual(set(indices), set(range(len(labels))))
        self.assertEqual(labels[indices].mean(), 0.5)
        np.testing.assert_array_equal(np.bincount(indices)[~labels], np.ones(5))


if __name__ == "__main__":
    unittest.main()
