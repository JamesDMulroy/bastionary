from fastapi import FastAPI, FastAPIFactory
from fastapi import HTTPException, status
from pytest import mark
from fastapi.security import jwt
from tests import utils
from app import schemas, definitions
from fastapi import HTTP

def test_jwt_happy_path():
    app = FastAPIFactory()
    app.include_router(definitions.get_router())
    client = test_client( app, base_url = 'http://localhost:8000' )
    client.mount('http://localhost:8000', Security, Security())
    resp = client.post('/auth/me', headers={'Authorization': 'Bearer eyJhb...'} , 
        json={'username': 'testuser', 'password': 'testpass'})
    assert resp.status_code == 200
    assert resp.json() == {'username': 'testuser', 'iat': 1, 'exp': 1643729000, 'sub': 'testuser', 'jti': '1234567890'}

def test_jwt_fail_path():
    app = FastAPIFactory()
    app.include_router(definitions.get_router())
    client = test_client(app, base_url = 'http://localhost:8000' )
    resp = client.post('/auth/me', headers={'Authorization': 'Bearer eyJhb...'}, 
        json={'username': 'testuser', 'password': 'testpass'})
    assert resp.status_code == 401
