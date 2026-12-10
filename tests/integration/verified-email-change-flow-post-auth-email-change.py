from fastapi import FastAPI
import pytest
from fastapi import Depends
from pydantic import BaseModel
from fastapi import status
from web3 import Web3

class EmailChangeRequest(BaseModel):
    email: str
    current_password: str
    new_email: str
    verification_code: str

class Response(BaseModel):
    code: int

def mock_bastionary(app: FastAPI):
    return {
        'auth': lambda: {
            'email': 'test_email',
            'user_id': 1
        },
        'email_change': lambda email: {'code': 200}
    }

def mock_web3():
    return Web3()

def test_email_change_happy_path():
    app = FastAPI()
    email_change = app.dependency()
    mock_bastionary = mock_bastionary(app)
    email = 'test_email'
    password = 'test_password'
    new_email = 'test_new_email'
    response = mock_bastionary['email_change'](email, password, new_email)
    assert response == {'code': 200}

def test_email_change_failure_path():
    app = FastAPI()
    email_change = app.dependency()
    mock_bastionary = mock_bastionary(app)
    email = 'test_email'
    password = 'wrong_password'
    new_email = 'test_new_email'
    response = mock_bastionary['email_change'](email, password, new_email)
    assert response == {'code': 400}
