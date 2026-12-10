import pytest
from fastapi import HTTPException
from fastapi import status
from fastapi import APIRoute
from fastapi import APIRouteHandler
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import HTTPException
from fastapi.requests import Request
from fastapi.responses import Response, Stream
import requests
import json
import unittest
from tests import TestClient

class TestUebaPersona:
    def test_get_status(self):
        client = TestClient(FastAPI())
        response = client.get('api/ueba-persona/status')
        assert response.status_code == status.HTTP_200_OK
        assert response.headers['Content-Type'] == 'application/json'
        assert response.json() == {'status': 'ok'}

    def test_get_status_not_found(self):
        client = TestClient(FastAPI())
        response = client.get('api/ueba-persona/status')
        assert response.status_code == status.HTTP_404_NOT_FOUND
