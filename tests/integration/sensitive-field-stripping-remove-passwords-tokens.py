import pytest

def strip_sensitive_fields(payload):
    return {k: v for k, v in payload.items() if k not in ['password', 'token', 'key']}

def test_sensitive_field_stripping_happy_path():
    payload = {
        'name': 'John Doe',
        'password': 'secret',
        'token': '123456',
        'key': 'value',
        'email': 'johndoe@example.com'
    }
    stripped_payload = strip_sensitive_fields(payload)
    assert stripped_payload == {'name': 'John Doe', 'email': 'johndoe@example.com'}

def test_sensitive_field_stripping_failure_path():
    payload = {
        'name': 'John Doe',
        'email': 'johndoe@example.com'
    }
    stripped_payload = strip_sensitive_fields(payload)
    assert stripped_payload == {'name': 'John Doe', 'email': 'johndoe@example.com'}
