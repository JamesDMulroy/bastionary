#!/usr/bin/env python
import pytest
import unittest
from app.services.saml_auth import SamlAuth

class TestSAMLAuth:
    def test_saml_idp_okta(self):
        saml_auth = SamlAuth('okta')
        user = saml_auth.get_user('username', 'password')
        assert user['username'] == 'john.doe'
        assert user['nameId'] == 'johndoe'

    def test_saml_idp_azuresad(self):
        saml_auth = SamlAuth('azuread')
        with pytest.raises(Exception):
            saml_auth.get_user('username', 'password')

            assert True
