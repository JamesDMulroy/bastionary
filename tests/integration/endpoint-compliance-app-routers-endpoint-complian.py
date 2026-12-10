#!/usr/bin/env python
from fastapi import status_codes, FastAPI, HTTPException
from fastapi import FastAPI
from fastapi import FastAPI
from fastapi import HTTPException
import pytest
import requests
from typing import Tuple
from fastapi import HTTPException

class TestEndpointCompliance:
    def test_status_200(self, client: FastAPI):
        # happy path: no errors
        response = client.get('/api/endpoint-compliance/status')
        assert response.status_code == 200
        assert response.json()['status'] == 'ok'

    def test_status_500(self, client: FastAPI):
        # failure path: no response from backend
        response = client.get('/api/endpoint-compliance/status')
        assert response.status_code == 500
        assert 'Error' in response.text
