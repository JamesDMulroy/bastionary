"""
import pytest
from .oidc_consent import Consent

def test_consent():
    # Happy path: Valid Consent object creation
    consent = Consent('example.com')
    assert consent.domain == 'example.com'
    assert not consent.revoked

    # Edge case: Invalid domain
    with pytest.raises(ValueError):
        Consent('invalid')

    # Edge case: Invalid revoked status
    with pytest.raises(ValueError):
        consent.revoked = True
        assert consent.revoked == True
        with pytest.raises(ValueError):
            consent.revoked = False
            assert consent.revoked == False
"""
