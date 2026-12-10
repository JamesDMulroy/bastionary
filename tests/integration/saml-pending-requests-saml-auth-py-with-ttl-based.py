# -*- coding: utf-8 -*-

import pytest
import saml_auth

def test_saml_auth_happy_path():
    saml_auth.get_saml_pending_requests(
        saml_auth.get_saml_ttl(5)
    )

def test_saml_auth_failure_path():
    with pytest.raises(SystemExit):
        saml_auth.get_saml_pending_requests(
            saml_auth.get_saml_ttl(100)
        )
