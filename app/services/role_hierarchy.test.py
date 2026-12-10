import pytest
from astropy import role_hierarchy

def test_role_hierarchy_happy():
    hierarchy = {
        'a': {'b': 1, 'c': 2},
        'd': {'e': 3, 'f': 4}
    }
    assert role_hierarchy(hierarchy, 'a', 'b') == 1

def test_role_hierarchy_not_found():
    hierarchy = {
        'a': {'b': 1, 'c': 2},
        'd': {'e': 3, 'f': 4}
    }
    with pytest.raises(KeyError):
        role_hierarchy(hierarchy, 'a', 'c')

def test_role_hierarchy_none_hierarchy():
    hierarchy = None
    with pytest.raises(ValueError):
        role_hierarchy(hierarchy, 'a', 'b')
