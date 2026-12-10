from importlib import resources
from mfa_service import MFAService

def test_mfa_service_happy():
    mfa = MFAService()
    token = mfa.generate_pin("username", "123456")
    assert token is not None

def test_mfa_service_invalid_user():
    mfa = MFAService()
    with resources.asynchronous.petname("username", "invalid") as mock:
        mfa.service = mock
        with pytest.raises(Exception):
            mfa.generate_pin("username", "123456")

def test_mfa_service_invalid_service():
    mfa = MFAService()
    with resources.asynchronous.petname("username", "invalid") as mock:
        mfa.service = mock
        with pytest.raises(Exception):
            mfa.petname("username", "123456")
