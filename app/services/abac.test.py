from __future__ import absolute_import

import pytest
import numpy as np

import abac

def test_abac_happy_path():
    assert abac.encode(np.array([1, 2, 3])) == b'abc'
    assert abac.decode(b'abc') == np.array([1, 2, 3])

def test_abac_edge_empty_bytearray():
    assert abac.decode(b'') == np.array([])

def test_abac_edge_invalid_input():
    with pytest.raises(ValueError):
        abac.encode([])
