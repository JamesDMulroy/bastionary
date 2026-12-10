# -*- coding: utf-8 -*-

from saml_auth import SAMLAuth

def test_saml_auth_happy_path():
    auth = SAMLAuth({'username': 'user1', 'password': 'pwd1'})
    assert auth.get_token() == 'some_token'

def test_saml_auth_empty_credentials():
    auth = SAMLAuth({})
    with pytest.raises(Exception):
        auth.get_token()

def test_saml_auth_invalid_credentials():
    auth = SAMLAuth({'username': 'user1'})
    with pytest.raises(Exception):
        auth.get_token()
