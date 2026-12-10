#!/usr/bin/env python

# Happy path
import pytest
from ..oidc_provider import OidcProvider

def test_oidc_provider_happy_path():
    provider = OidcProvider(
        client_id='test_client_id',
        client_secret='test_client_secret',
        token_url='https://test.oidc.com/token'
    )
    provider.authenticate('username', 'password')
    assert provider.access_token is not None

# Edge case 1: invalid credentials
def test_oidc_provider_invalid_credentials():
    provider = OidcProvider(
        client_id='test_client_id',
        client_secret='test_client_secret',
        token_url='https://test.oidc.com/token'
    )
    with pytest.raises(AssertionError):
        provider.authenticate('invalid_username', 'invalid_password')

# Edge case 2: no credentials
def test_oidc_provider_no_credentials():
    provider = OidcProvider(
        client_id=None,
        client_secret=None,
        token_url='https://test.oidc.com/token'
    )
    with pytest.raises(AssertionError):
        provider.authenticate('username', 'password')
