# -*- coding: utf-8 -*-
import os
import json
import requests
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from pydantic import BaseModel
from fastapi import FastAPI

from .routers.edr_isolation import edr_isolation

def test_edr_isolation_status_get():
    app = FastAPI()

    # mock
    app.mount('http://', 'sanic', host='127.0.0.1:8000')
    edr = EDRIsolation()
    edr.set_test()

    client = test_client = requests.session()

    def mock_get():
        return {
            "message": "OK",
            "code": 0,
            "data": {}
        }

    client.get(
        'http://localhost:8000/api/edr-isolation/status',
        headers={'Authorization': 'Bearer token', 'Accept': 'application/json'},
        cookies={}
    )

    response = client.get('http://localhost:8000/api/edr-isolation/status')

    assert response.status_code == 200
    assert response.json() == mock_get()

    def test_edr_isolation_status_get_failure():
        app = FastAPI()

        # mock
        app.mount('http://', 'sanic', host='127.0.0.1:8000')
        edr = EDRIsolation()
        edr.set_test()

        client = test_client = requests.session()

        def mock_get():
            return {
                "message": "error",
                "code": 1,
                "data": {}
            }

        client.get(
            'http://localhost:8000/api/edr-isolation/status',
            headers={'Authorization': 'Bearer token', 'Accept': 'application/json'},
            cookies={}
        )

        response = client.get('http://localhost:8000/api/edr-isolation/status')

        assert response.status_code == 500
        assert 'message' not in response.json()
