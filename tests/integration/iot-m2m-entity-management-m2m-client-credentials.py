# -*- coding: utf-8 -*-
import pytest
import requests
from yourproject import routers, services

@pytest.mark.parametrize(
    "grant, client_id, client_secret, access_token, expected_status_code",
    [
        ('happy', 'test_client_id', 'test_client_secret', 'granted_token', 200),
        ('sad', 'invalid_client_id', '', '', 401)
    ]
)
def test_m2m_client_credentials_grant(client, grant, client_id, client_secret, access_token, expected_status_code):
    # Mocking the M2M service response
    m2m_service = services.M2MService()
    m2m_service.set_response(status_code=expected_status_code)

    # Create the M2M client
    m2m_client = routers.M2MClient(m2m_service, grant, client_id, client_secret)

    # Send the POST /m2m/token request to obtain credentials
    response = m2m_client.post_credentials()
    assert response.status_code == expected_status_code
    if expected_status_code == 200:
        assert response.json()['access_token'] == access_token
    else:
        assert response.json() is None
