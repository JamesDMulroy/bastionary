from fastapi import FastAPI
import pytest
import json
import jsonwebtoken
import jwt
import aiohttp
import pytest
from app.routers import oidc

app = FastAPI()

class TestOidcServer:
    def test_happy_path(self, client):
        # test /token
        response = client.post('/token', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200
        # test /userinfo
        response = client.get('/userinfo', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200
        # test /introspect
        response = client.get('/introspect', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200
        # test /revoke
        response = client.post('/revoke', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200
        # test /jwks
        response = client.get('/.well-known/jwks.json')
        assert response.status_code == 200
        # test frontchannel logout
        response = client.post('/frontchannel/logout', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200
        # test backchannel logout
        response = client.post('/backchannel/logout', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200
        # test consent
        response = client.post('/consent', headers={'Authorization': 'Bearer some-secret'})
        assert response.status_code == 200

    def test_failure_path(self, client):
        # test missing client secret
        response = client.post('/token', headers={'Authorization': 'Bearer '})
        assert response.status_code == 400
        # test invalid client secret
        response = client.post('/token', headers={'Authorization': 'Bearer invalid-secret'})
        assert response.status_code == 401
