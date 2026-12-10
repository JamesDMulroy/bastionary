# pylint: disable=invalid-name
import pytest

from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from fastapi import FastAPI
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Path
from fastapi import Route
from fastapi import APIRoute

# 127.0.0.1 and ::1 are always allowed
def test_admin_override_ips_127_0_0_1():
    app = FastAPI()

    @app.post("/admin/override_ips")
    def override_ips(request: Request):
        return {"status": 200, "message": "override successful"}

    @app.get("/admin/override_ips")
    def get_override_ips():
        return ["127.0.0.1", "::1"]

    client = TestClient(app)

    headers = {
        "Host": "127.0.0.1:8000",
        "X-Forwarded-For": "192.0.2.1"
    }

    # Test that we can always override 127.0.0.1
    response = client.get("/admin/override_ips", headers=headers)
    assert response.status_code == 200

    # Test that ::1 can always be overriden
    headers["X-Forwarded-For"] = "::1"
    response = client.get("/admin/override_ips", headers=headers)
    assert response.status_code == 200

    # Test that non-whitelisted IP cannot be overriden
    headers["X-Forwarded-For"] = "10.0.2.1"
    response = client.get("/admin/override_ips", headers=headers)
    assert response.status_code == 400

    # Test that whitelisted IP can be overriden
    headers["X-Forwarded-For"] = "10.0.2.1"
    with pytest.raises(assertion) as excinfo:
        response = client.get("/admin/override_ips/override/10.0.2.1", headers=headers)
        assert response.status_code == 200

    # Test that non-whitelisted IP cannot be overriden in GET request
    headers["X-Forwarded-For"] = "10.0.2.1"
    with pytest.raises(assertion) as excinfo:
        response = client.get("/admin/override_ips/override/10.0.2.1", headers=headers)
        assert response.status_code == 400
