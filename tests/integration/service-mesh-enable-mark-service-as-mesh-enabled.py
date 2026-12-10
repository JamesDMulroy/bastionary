import pytest

from typing import Dict, Optional

from fastapi import FastAPI
from fastapi.encoders import JSONable
from fastapi.requests import Request
from fastapi.responses import Response
from fastapi.routing import APIRoute
from fastapi.utils import (
    app_context,
    app_route_context,
    request_context,
    request_route_context,
    route_context,
    state,
)

from pytest import assert_
from pytest import eq_
from fastapi import FastAPI
from fastapi import status_codes
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import Route
from fastapi import FastAPI

class TestServiceMesh:
    async def test_service_mesh_enabled(self, fastapi_app: FastAPI):
        fastapi_app.dependency = True

        with app_context():
            response = await fastapi_app.test_client().get("/test_path")

            assert response.status_code == 200

        with request_context():
            assert response.json == {"service": "mesh-enabled"}

        with app_route_context():
            assert response.json == {"service": "mesh-enabled"}

        with route_context():
            assert response.json == {"service": "mesh-enabled"}

    def test_service_mesh_disabled(self, fastapi_app: FastAPI):
        fastapi_app.dependency = False

        with app_context():
            response = await fastapi_app.test_client().get("/test_path")

            assert response.status_code == 503

        with request_context():
            assert response.json == {"error": "Service Unavailable"}
