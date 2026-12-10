import pytest

from saml_auth import SAMLIdentityProvider

class TestIdentityProvider:
    def test_happy_path(self):
        provider = SAMLIdentityProvider('https://example.com/metadata')
        provider.parse_metadata()
        response = provider.get_assertion('exampleUser')
        assert response is not None

    def test_parse_metadata_failure(self):
        provider = SAMLIdentityProvider('https://example.com/nonexistent/metadata')
        with pytest.raises(Exception):
            provider.parse_metadata()
