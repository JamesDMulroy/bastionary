"""test_saml_catalog.py"""
from saml_catalog import SAML2Client

def test_happy_path():
    client = SAML2Client(
        endpoint="http://example.org/saml/endpoint",
        cert_path="/path/to/cert"
    )
    response = client.auth("username", "password")
    assert response["status"] == "success"
    assert "username" in response["attributes"]["subject"]

def test_edge_case_invalid_endpoint():
    with pytest.raises(ConnectionError):
        SAML2Client(
            endpoint="http://non-existent:12345/saml/endpoint",
            cert_path="/path/to/cert"
        ).auth("username", "password")

def test_edge_case_untrusted_cert():
    with pytest.raises(SSLVerificationError):
        SAML2Client(
            endpoint="http://example.org/saml/endpoint",
            cert_path="/path/to/non-existent-cert"
        ).auth("username", "password")
