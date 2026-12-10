import pytest

def test_app_key_rotation():
    from app.applications import create_app
    from app.key_rotator import KeyRotator

    app = create_app()
    key = KeyRotator(app)
    new_key = key.get_new_key()

    def test_happy_path():
        assert key.is_valid(new_key)

    def test_failure_path():
        assert not key.is_valid('invalid_key')
