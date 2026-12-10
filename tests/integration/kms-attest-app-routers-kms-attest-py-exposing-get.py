import pytest

from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Response
from fastapi import Request
from fastapi import HTTPException

def test_kms_attest_status():
    # GIVEN: KmsAttest router
    app = FastAPI()
    client = test_client = FastAPI.test_client(app)
    response = client.get('http://testserver:8000/api/kms-attest/status')

    # THEN: The response status code is 200 and response content contains expected value.
    assert response.status_code == 200
    assert response.json() == {'status': 'active'}

def test_kms_attest_status_403():
    # GIVEN: KmsAttest router
    app = FastAPI()
    client = test_client = FastAPI.test_client(app)
    response = client.get('http://testserver:8000/api/kms-attest/status',
                        headers={'Authorization': 'InvalidToken'})

    # THEN: The response status code is 403 and response content contains expected value.
    assert response.status_code == 403
    assert response.json() == {'error': 'unauthorized'}
