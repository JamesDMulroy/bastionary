import pytest
import json
import responses
from app import services

def test_token_exchange_success():
    # Set up a valid client credentials exchange request
    url = 'https://example.com/oidc/token'
    response = responses.Request()
    response.url = url
    response.status = 200
    response.content = '{"access_token": "123456789"}'

    # Mock client credentials exchange response
    client_credentials = services.OIDC()
    response = client_credentials.exchange_request(
        grant_type='urn:ietf:params:oauth:grant-type:token-exchange',
        client_id='test_client',
        client_secret='test_secret',
        scope='openid.example.com'
    )
    assert response.status == 200
    assert response.content == '{"access_token": "123456789"}'

    # Mock token validation response
    token_response = responses.Request()
    token_response.url = url
    token_response.status = 200
    token_response.content = '{"access_token": "123456789"}'
    token_response.content = json.dumps({
        'access_token': '123456789',
        'id_token': 'abc',
        'token_type': 'urn:ietf:params:oauth:access-token-type:something',
        'expires_in': 10000,
        'act': '123456789'  # Act claim should match the access token
    })

    # Perform the token exchange with validation
    result = services.Bastionary()
    result._oidc_url = url
    result._token_response = token_response

    # Check that the token exchange was successful
    result.exchange_token(
        grant_type='urn:ietf:params:oauth:grant-type:token-exchange',
        client_id='test_client',
        client_secret='test_secret',
        scope='openid.example.com'
    )
    assert result.status == 200
    assert result.content == '{"access_token": "123456789"}'

def test_token_exchange_failure():
    # Set up a invalid client credentials exchange request
    url = 'https://example.com/oidc/token'
    response = responses.Request()
    response.url = url
    response.status = 400
    response.content = '{"error": "invalid_client_credentials"}'

    # Mock client credentials exchange response
    client_credentials = services.OIDC()
    with pytest.raises(responses.StatusCodeError):
        client_credentials.exchange_request(
            grant_type='urn:ietf:params:oauth:grant-type:token-exchange',
            client_id='test_client',
            client_secret='test_secret',
            scope='openid.example.com'
        )
