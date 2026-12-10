# pytest -s
import pytest
from saml_idp import SAMLIdp

def test_saml_idp_okta_prebuilt_success():
    saml = SAMLIdp(
        name="okta",
        provider="prebuilt",
        client_id="client_id_123",
        client_secret="client_secret_123",
        issuer="https://example.com/issuer",
        audience="https://example.com/audience",
        login_url="https://example.com/login",
        logout_url="https://example.com/logout",
        token_url="https://example.com/token",
        username="username",
        password="password"
    )
    assert saml.is_authenticated()
    assert saml.get_access_token()

def test_saml_idp_okta_prebuilt_failure():
    saml = SAMLIdp(
        name="okta",
        provider="prebuilt",
        client_id="invalid_client_id"
    )
    with pytest.raises(Exception):
        saml.is_authenticated()
        saml.get_access_token()
