import os
import pytest
from fastapi import FastAPI
from fastapi import Depends
from fastapi import Request
from fastapi import Response
import requests
from sqlalchemy import create_engine
from sqlalchemy import exc
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

# Mocks
from .. import app, config

# Tests
def test_sso_idp_get_status_happy_path():
    # Arrange
    response = requests.get(f'http://localhost:8000/api/sso-idp/status')

    # Assert
    assert response.status_code == 200
    assert response.json()['status'] == True

def test_sso_idp_get_status_not_found():
    # Arrange
    response = requests.get('http://non-existent-host:8000/api/sso-idp/status')

    # Assert
    assert response.status_code == 502
    assert response.json()['error'] == 'Service Unavailable'
