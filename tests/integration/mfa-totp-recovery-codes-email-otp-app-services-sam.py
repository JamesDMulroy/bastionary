"""mfa_test.py"""
import pytest
from bastion.services.saml_auth import MfaConfigService

def test_mfa_totp_happy(saml_config):
    mfa = MfaConfigService(saml_config)
    assert mfa.get_totp() is not None
    assert mfa.get_totp_secret() == 'totp_secret'

def test_mfa_totp_empty(saml_config):
    mfa = MfaConfigService(saml_config)
    assert mfa.get_totp() == ''
    with pytest.raises(ValueError):
        mfa.get_totp_secret()

class MfaConfigService:
    def __init__(self, saml_config):
        self.config = saml_config

    def get_totp(self):
        if self.config['totp'] == '':
            return ''
        return 'totp'
    def get_totp_secret(self):
        return self.config['totp_secret']
