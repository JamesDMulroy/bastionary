from typing import Dict, List, Any

import pytest

from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
import json
from jsonschema import validate
from typing import Dict, Any, List
from pydantic import BaseModel
import requests
from fastapi import FastAPI

API_ROOT_URL = "https://example.com/api"  # dummy value

def test_enterprise_admin_portal_happy_path():
    app = FastAPI()
    app.add_api(
        {
            "/api/enterprise_admin_portal": {
                "get": {
                    "summary": "Get the enterprise admin portal UI",
                    "description": "Get the enterprise admin portal UI",
                    "operationId": "GetEnterpriseAdminPortalUI",
                    "responses": {
                        "200": {
                            "description": "Enterprise Admin Portal UI",
                            "schema": {
                                "title": "Enterprise Admin Portal UI",
                                "type": "object"
                            }
                        }
                    }
                }
            }
        }
    )

    async def test_enterprise_admin_portal_happy_path():
        response = await app.test_client().get(
            f"{API_ROOT_URL}/api/enterprise_admin_portal"
        )
        assert response.status_code == 200

    response = test_enterprise_admin_portal_happy_path()
    assert response.status_code == 200

def test_enterprise_admin_portal_failure_path():
    app = FastAPI()

    async def test_enterprise_admin_portal_failure_path():
        with pytest.raises(Exception):
            response = await app.test_client().get(
                f"{API_ROOT_URL}/api/enterprise_admin_portal"
            )
            assert response.status_code == 404

    response = test_enterprise_admin_portal_failure_path()
    assert response is None
