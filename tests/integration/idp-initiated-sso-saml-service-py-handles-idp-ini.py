import pytest
from app.services.saml_auth import saml_auth

def test_saml_init_sso_happy_path():
    saml_response = {'AuthnContext': 'test_context',
                    'AuthnInstant': '2020-01-01 00:00:00',
                    'AuthnNameID': 'test_name',
                    'AuthnRole': 'test_role',
                    'AuthnAuthnAssertion': 'test_assertion'}

    response = saml_auth.init_sso(saml_response)
    assert response['username'] == 'test_name'

def test_saml_init_sso_failure_path():
    saml_response = {'AuthnContext': 'test_context',
                    'AuthnInstant': '2020-01-01 00:00:00'}

    with pytest.raises(ValueError):
        saml_auth.init_sso(saml_response)
