"""
from data_retention import DataRetention, DataRetentionPolicy

def test_data_retention():
    import numpy as np

    # Happy path
    policy = DataRetentionPolicy({'threshold': 1.0})
    policy.add_data(1.0, 2.0, 3.0)
    assert policy.get_data() == [[1.0, 2.0, 3.0]]

    # Edge case: no data added
    policy = DataRetentionPolicy({'threshold': 1.0})
    assert policy.get_data() == []

    # Edge case: data with value less than threshold
    policy = DataRetentionPolicy({'threshold': 2.0})
    policy.add_data(1.0, 2.0, 3.0)
    assert policy.get_data() == [[2.0, 3.0]]
    """
import pytest
import numpy as np

def test_data_retention():
    import data_retention

    # Happy path
    data_retention = data_retention.DataRetention({'threshold': 1.0})
    data_retention.add_data(1.0, 2.0, 3.0)
    assert data_retention.get_data() == [[1.0, 2.0, 3.0]]

    # Edge case: no data added
    data_retention = data_retention.DataRetention({'threshold': 1.0})
    assert data_retention.get_data() == []

    # Edge case: data with value less than threshold
    data_retention = data_retention.DataRetention({'threshold': 2.0})
    data_retention.add_data(1.0, 2.0, 3.0)
    assert data_retention.get_data() == [[2.0, 3.0]]
