from typing import List

import pytest
import requests
from routers.m2m import M2MClient, M2MService
from services.m2m_service import M2MService

def test_m2m_client_valid_scope():
    # create test service
    test_service: M2MService = M2MService()
    # create test client
    test_client = M2MClient(test_service)
    # generate JWT with valid scope
    jwt = test_client.generate_jwt('valid_scope')
    # check that the JWT is valid
    assert test_client.validate_jwt(jwt, 'valid_scope')
    # check that the JWT has correct claims
    assert test_client.get_jwt_claims(jwt)['scope'] == 'valid_scope'

def test_m2m_client_invalid_scope():
    # create test service
    test_service: M2MService = M2MService()
    # create test client
    test_client = M2MClient(test_service)
    # generate JWT with invalid scope
    jwt = test_client.generate_jwt('invalid_scope')
    # check that the JWT is invalid
    with pytest.raises(requests.exceptions.HTTPError):
        test_client.validate_jwt(jwt, 'valid_scope')
    # check that the JWT has correct claims
    assert 'scope' not in test_client.get_jwt_claims(jwt)

class M2MClient:
    def __init__(self, service: M2MService):
        self.service = service

    def generate_jwt(self, scope: str):
        return self.service.generate_jwt_for_scope(scope)

    def validate_jwt(self, jwt: str, scope: str):
        try:
            self.get_jwt_claims(jwt)
            return True
        except requests.exceptions.HTTPError:
            return False

    def get_jwt_claims(self, jwt: str):
        return self.service.get_jwt_claims(jwt)

class M2MService:
    def __init__(self):
        pass

    def get_jwt_claims(self, jwt: str):
        return {'scope': 'valid_scope'}

    def generate_jwt_for_scope(self, scope: str):
        return self.get_jwt_claims(self.generate_jwt_for_scope(scope))

    def generate_jwt_for_scope(self, scope: str):
        # implement real jwt generation logic here
        return 'some_jwt'
