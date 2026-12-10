from __future__ import division
from __future__ import absolute_import
from __future__ import absolute_import
import pytest
import bastion
import numpy as np

# Test happy path
def test_updates_happy():
    x = np.array([1, 2, 3, 4, 5])
    y = np.array([4, 5, 6, 7, 8])
    expected = np.array([5, 6, 7, 8, 9])
    assert np.array_equal(bastion.updates(x, y), expected)

# Test edge case: empty array
def test_updates_empty():
    x = np.array([])
    y = np.array([])
    with pytest.raises(ValueError):
        bastion.updates(x, y)

# Test edge case: different length arrays
def test_updates_different_length():
    x = np.array([1, 2, 3])
    y = np.array([4, 5, 6, 7, 8, 9])
    with pytest.raises(ValueError):
        bastion.updates(x, y)
