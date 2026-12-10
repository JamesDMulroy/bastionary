import pytest
from fastapi import status
from fastapi.test import assert_response, client
from .conftest import test_data

def test_get_email_security_status(test_client, db):
    resp = test_client.get('/api/email-security/status')
    assert resp.status_code == status.HTTP_200_OK
    assert resp.json() == test_data['email_security_status']

def test_get_email_security_status_no_auth_fails(test_client, db):
    resp = test_client.get('/api/email-security/status', headers={
        'Authorization': 'InvalidToken'
    })
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED
