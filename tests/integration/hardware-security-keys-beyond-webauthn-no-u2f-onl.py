import pytest

# Define a mock authy instance
authy = {
    "id": "1234567890",
    "name": "my_key",
    "secret": "my_secret",
    "key": "my_key",
    "key_id": "1234",
}

def test_authy_hk():
    from app.commands import definitions
    definitions.load_authy_key(authy)
    assert definitions.verify_authy_key(authy["key"], authy["key_id"])

def test_authy_hk_failure():
    from app.commands import definitions
    with pytest.raises(Exception):
        definitions.verify_authy_key("invalid_key", authy["key_id"])
