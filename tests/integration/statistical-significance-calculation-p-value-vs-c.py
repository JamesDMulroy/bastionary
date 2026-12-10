# -*- coding: utf-8 -*-

from __future__ import absolute_import
import numpy as np
import pytest

class TestServicesAbTesting:
    def test_experiment_results(self):
        # Arrange
        from services import ab_testing
        results = ab_testing.get_experiment_results("test_experiment")

        # Assert
        assert results['p_value_control'] == 1

        # Assert
        assert results['ci_control'] == (0, 1)

    def test_experiment_results_failure(self):
        # Arrange
        from services import ab_testing
        results = ab_testing.get_experiment_results("test_experiment_with_bad_data")

        # Assert
        assert results['p_value_control'] is None

        # Assert
        assert results['ci_control'] is None
