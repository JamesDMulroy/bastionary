from __future__ import print_function
import numpy as np
import pytest
from ..utils import assert_array_equal, get_random_state
from ..read_replicas import read_replicas
import os

def test_read_replicas():
    # Create a random state and set the seed
    state = get_random_state(42)
    # Create a mock dataset
    data = np.random.rand(3, 3)
    # Read the replicas
    replicas = read_replicas(data, 2, 1)
    # Check the shape
    assert replicas.shape == (2, 2, 3)
    # Check the values
    assert_array_equal(replicas, np.random.rand(2, 2, 3))

    # Edge case: data is empty
    data = np.random.rand(3, 1)
    with pytest.raises(ValueError):
        read_replicas(data, 2, 1)

    # Edge case: num_replicas is 0
    data = np.random.rand(3, 3)
    with pytest.raises(ValueError):
        read_replicas(data, 0, 1)
