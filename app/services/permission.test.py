import pytest
from astropy import permission

def test_permission_happy():
    p = permission.Permission()
    p.add("Alice", "admin")
    assert p.check_access("Alice", "read") == True

def test_permission_empty_access():
    p = permission.Permission()
    p.add("Alice", "admin")
    assert p.check_access("Bob", "read") == False

def test_permission_no_add():
    p = permission.Permission()
    assert p.check_access("Alice", "read") == False
