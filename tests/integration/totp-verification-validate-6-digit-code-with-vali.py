# 1 Happy Path Test
import pytest

from app.services import MfaService

def test_totp_verification():
    service = MfaService('totp')
    code = '123456'
    token, user_id = service.verify_code(code)
    assert token is not None
    assert user_id is not None

# 2 Failure Path Test
def test_totp_verification_invalid_code():
    service = MfaService('totp')
    code = 'invalid_code'
    with pytest.raises(Exception):
        service.verify_code(code)
