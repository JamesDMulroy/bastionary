"""
import pytest
import os

import bastion.core.site as site
import bastion.core.types as types
from bastion.core import get_site_index

# Fixtures
@pytest.fixture
def tmp_path():
    return os.path.join(os.path.dirname(__file__), 'tmp')

# Tests
def test_get_site_index(tmp_path):
    # Test happy path: get site index for Zoneity
    assert get_site_index('zonelock') == 'site/zonelock/index.html'

def test_get_site_index_non_existent_product(tmp_path):
    # Test failure path: get site index for non-existent product
    with pytest.raises(FileNotFoundError):
        get_site_index('non-existent-product')
    """
