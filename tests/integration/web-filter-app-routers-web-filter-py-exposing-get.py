import pytest

from fastapi import FastAPI
from fastapi.test import Client
from fastapi import Request

class WebFilterTestFastAPI:
    async def test_web_filter_status(self):
        app = FastAPI()
        app.include_router('app.routers.web_filter')
        client = Client(app)
        response = client.get('api/web-filter/status')
        assert response.status_code == 200

    async def test_web_filter_status_no_auth(self):
        app = FastAPI()
        app.include_router('app.routers.web_filter')
        client = Client(app)
        response = client.get('api/web-filter/status', headers={'Authorization': 'Bearer invalid_token'})
        assert response.status_code == 401
