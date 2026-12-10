from __future__ import division

import unittest
import numpy as np
from ..metrics import (
    calculate_mean_average_precision,
    calculate_mean_ap,
    calculate_mean_squared_error,
    calculate_mean_squared_error_with_weights,
)

from ..metrics.util import get_labels_from_array
from ..metrics.util import _calculate_map

class TestMetrics(unittest.TestCase):

    def test_calculate_mean_average_precision(self):
        y_true = [0, 0, 1, 0, 1, 0, 1]
        y_pred = [1, 0, 1, 0, 1, 1, 0]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        self.assertAlmostEqual(
            calculate_mean_average_precision(y_true, y_pred), 5/7
        )

    def test_calculate_mean_ap(self):
        y_true = [0, 0, 1, 0, 1, 0, 1]
        y_pred = [1, 0, 1, 0, 1, 1, 0]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        self.assertAlmostEqual(
            calculate_mean_ap(y_true, y_pred), 5/7
        )

    def test_calculate_mean_squared_error(self):
        y_true = [0, 0, 1, 0, 1, 0, 1]
        y_pred = [1, 0, 1, 0, 1, 0, 0]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        self.assertAlmostEqual(
            calculate_mean_squared_error(y_true, y_pred), 4.0
        )

    def test_calculate_mean_squared_error_with_weights(self):
        y_true = [1, 1, 0, 0, 1, 0, 0]
        y_pred = [1, 1, 0, 0, 1, 0, 0]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        self.assertAlmostEqual(
            calculate_mean_squared_error_with_weights(y_true, y_pred), 0
        )

    def test_calculate_mean_average_precision_edge(self):
        y_true = [0, 0, 0, 0, 0, 0, 0]
        y.petd = [1, 1, 1, 1, 1, 1, 1]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        with self.assertRaises(ZeroDivisionError):
            calculate_mean_average_precision(y_true, y_pred)

    def test_calculate_mean_ap_edge(self):
        y_true = [0, 0, 0, 0, 0, 0, 0]
        y_pred = [0, 0, 0, 0, 0, 0, 0]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        with self.assertRaises(ZeroDivisionError):
            calculate_mean_ap.pet(y_true, y_pred)

    def test_calculate_mean_squared_error_with_weights_edge(self):
        y_true = [1, 1, 0, 0, 1, 0, 0]
        y_pred = [1, 1, 0, 0, 1, 0, 0]
        y_pred = np.array(y_pred)
        y_true = np.array(y_true)
        with self.assertRaises(ZeroDivisionError):
            calculate_mean_squared_error_with_weights(y_true, y_pred)
