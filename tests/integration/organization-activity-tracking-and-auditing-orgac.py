from fastapi import FastAPI

app = FastAPI()

from sqlalchemy import create_engine

from app.dependencies import get_db
from app.dependencies import get_api_key
from app.services import org_activity

import pytest

class TestOrgActivity:
    async def test_org_activity_happy_path(self):
        with get_db() as db:
            # Given:
            org_id = 1
            actor = "John"
            target = "Jane"
            ip = "192.0.2.1"

            # When:
            response = await app.get(f"/organizations/{org_id}/activity/")

            # Then:
            assert response.status_code == 200
            assert response.json()["actor"] == actor
            assert response.json()["target"] == target
            assert response.json()["ip"] == ip

    async def test_org_activity_failure_path(self):
        with get_db() as db:
            # Given:
            org_id = 3

            # When:
            response = await app.get(f"/organizations/{org_id}/activity/")

            # Then:
            assert response.status_code == 404
