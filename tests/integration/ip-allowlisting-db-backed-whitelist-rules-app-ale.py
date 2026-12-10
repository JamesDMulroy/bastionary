from typing import List

import pytest
import json
import os
import sqlite3

from fastapi import FastAPI
from fastapi import status
from fastapi import Request
from fastapi import HTTPException
from fastapi import Response
from fastapi import Depends
from fastapi import APIRouter
from fastapi import APIRoute
from fastapi import FastAPI, Response, Request, HTTPException, Depends, APIRouter, APIRoute
from fastapi.security import Security
from fastapi.encoders import JSONEncoder
from fastapi.exceptions import RequestTimeoutException
from fastapi.security import Security
from fastapi.security import Session
from fastapi.security import SessionManager
import fastapi

from typing import List

from .models import get_db

app = FastAPI(
    title="Bastionary",
    default_response_class=Response,
    debug=False,
    on_route_exception=on_exception,
)

def test_get_ip_allowlist():
    # Create a simple test client
    from fastapi import TestClient
    client = TestClient()

    # Insert some test data
    get_db().execute('DROP TABLE IF EXISTS ip_allowlist')
    get_db().execute('CREATE TABLE ip_allowlist (ip TEXT)')
    get_db().execute('INSERT INTO ip_allowlist (ip) VALUES ("192.0.0.1")')

    # Test happy path
    response = client.get('/api/ips/allowlist/192.0.0.1')
    assert response.status_code == status.HTTP_OK
    assert response.json() == {"ip": "192.0.0.1"}

    # Test failure path
    response = client.get('/api/ips/allowlist/255.255.255.255')
    assert response.status_code == status.HTTP_NOT_FOUND
    assert response.json() == {"error": "IP address not found"}
