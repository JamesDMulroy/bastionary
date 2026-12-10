from fastapi import FastAPI
from pydantic import BaseModel, Field
from fastapi import FastAPI
from app import create_app
from typing import List
import pytest

app = create_app()

class TenantIsolationTestModel(BaseModel):
    tenant_id: int
    isolation_level: str

class ResponseModel(BaseModel):
    data: List[TenantIsolationTestModel]

class TestCase:
    async def test_happy_path(self):
        response = client.request('POST', 'admin/tenant/verify-isolation')
        assert response.json()[0] == {'tenant_id': 1, 'isolation_level': 'low'}

    async def test_fail(self):
        response = client.request('POST', 'admin/tenant/verify-isolation')
        assert response.status_code == 500

def test_tenant_isolation(test_app):
    client = test_app.test_client()
    test_case = TestCase()

    await test_case.test_happy_path()
    await test_case.test_fail()
