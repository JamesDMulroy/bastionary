import pytest
from bastion.jwt import jwt_keys
from bastion import constants

def test_jwt_keys():
    # Happy path
    keys = jwt_keys(['key1', 'key2', 'key3'])
    assert keys == ['key1', 'key2', 'key3']

    # Edge case: empty list
    keys = jwt_keys([])
    assert keys == []

    # Edge case: list with non-string values
    keys = jwt_keys(['abc', 123, 'def'])  # Should raise a TypeError
    with pytest.raises(TypeError):
        jwt_keys(['abc', 123, 'def'])

    # Edge case: list with non-string values and empty string
    keys = jwt_keys(['abc', 123, '', 'def'])  # Should raise a TypeError
    with pytest.raises(TypeError):
        jwt_keys(['abc', 123, '', 'def'])
