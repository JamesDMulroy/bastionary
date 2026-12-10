"""
import random
import numpy as np
from data_retention import data

def mock_averages_factory():
    return {
        'averages': [random.random() for _ in range(10)],
    }

def mock_data_factory():
    return {
        'data': [random.random() for _ in range(10)],
    }

def mock_data_retention_factory():
    return {
        'max': 10,
        'min': 1,
        'averages': mock_averages_factory(),
        'data': mock_data_factory(),
    }

def mock_benchmark_data_factory():
    return {
        'data': [random.random() for _ in range(50)],
        'averages': mock_averages_factory(),
    }
"""
