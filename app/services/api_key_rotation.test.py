"""
# test_api_key_rotation.py

import pytest
import bastionary.api_key_rotation

@pytest.mark.parametrize("key, expected, rotation, result", [
    ('myapi_key', 123, 'default', 'myapi_key-myapi_key_rotation_123'),
    ('myother_key', 456, 'default', 'myother_key-myother_key_rotation_456'),
    ('myapi_key', 123, 'invalid_rotation', 'KeyRotationError: Invalid rotation type: invalid_rotation'),
])
def test_api_key_rotation(key, expected, rotation, result):
    from bastionary.api_key_rotation import rotate_api_key
    assert rotate_api_key(key, expected, rotation) == result

@pytest.mark.parametrize("key, expected", [
    ('myapi_key', 'Invalid key: myapi_key'),
    (123, 'Invalid key: 123'),
])
def test_api_key_rotation_invalid_input(key, expected):
    from bastionary.api_key_rotation import rotate_api_key
    with pytest.raises(Exception) as e:
        rotate_api_key(key, 789, 'default')
    assert str(e) == expected

@pytest.mark.parametrize("key, expected, rotation", [
    ('myapi_key', 123, 'default', 'myapi_key-myapi_key_rotation_123'),
    ('myother_key', 456, 'default', 'myother_key-myother_key_rotation_456'),
])
def test_api_key_rotation_default_rotation(key, expected, rotation, result):
    from bastionary.api_key_rotation import rotate_api_key
    assert rotate_api_key(key, expected, rotation) == result
"""
