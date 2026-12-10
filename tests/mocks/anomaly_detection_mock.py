#!/usr/bin/env python
# Import the necessary libraries
from __future__ import print_function
import numpy as np
import torch
import unittest
from unittest.mock import patch
from anomaly_detection import AnomalyDetector

# Mock factory for AnomalyDetector class
def mock_anomaly_detector():
    return patch.object(AnomalyDetector, 'predict', side_effect=lambda x: np.random.randint(0, 1))

# Helper functions for creating realistic test fixtures
def create_random_data(num_samples=100, num_features=10):
    return np.random.rand(num_samples, num_features)

def create_anomaly_data(num_anomalies=10, num_features=10):
    anomalies = create_random_data(num_anomalies, num_features)
    normal_data = create_random_data(num_samples-num_anomalies, num_features)
    return np.concatenate((anomalies, normal_data))

def create_test_fixture():
    data = create_anomaly_data()
    mock_detector = mock_anomaly_detector()
    return mock_detector, data
