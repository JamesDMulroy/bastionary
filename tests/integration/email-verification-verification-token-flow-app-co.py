import pytest

from app import definitions

@pytest.mark.parametrize("email, verification_token, result", [
    ("example@example.com", "1234567890", True),
])
def test_verify_email(definitions, email, verification_token, result):
    verification_result = definitions.verify_email(email, verification_token)
    assert verification_result == result

@pytest.mark.parametrize("email, verification_token, result", [
    ("example2@example.com", "wrong_token", False),
])
def test_verify_email_failed(definitions, email, verification_token, result):
    with pytest.raises(Exception):
        definitions.verify_email(email, verification_token)
    assert definitions.get_email_status(email) == result
