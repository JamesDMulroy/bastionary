# -*- coding: utf-8 -*-

# test_enterprise_portal.py

import sys
import pytest
from enterprise_portal import EnterprisePortal, get_data  # noqa: 402

# Fixtures
@pytest.fixture
def data():
    return {'a': 1, 'b': 2, 'c': 3}

# Tests
def test_happy_path(data):
    assert get_data('a', data) == 1
    assert get_data('b', data) == 2
    assert get_data('c', data) == 3

def test_edge_case_empty_dict():
    with pytest.raises(KeyError):
        get_data('z', {})

def test_edge_case_missing_key():
    with pytest.raises(KeyError):
        get_data('z', {'a': 1, 'b': 2, 'd': 3})
