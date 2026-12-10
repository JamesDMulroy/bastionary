# -*- coding: utf-8

import json
import pytest
from fastapi import HTTPException
from fastapi import FastAPI
import pytest
from fastapi import Request
from tests.integration.utils import get_test_client
from tests.integration.utils import get_test_app
from tests.integration.utils import get_test_data

class TestRegistryScanAPI:
    async def test_registry_scan_success(self):
        client = get_test_client()
        response = client.get('/api/registry-scan/status')
        assert response.status_code == 200
        assert response.json()

    async def test_registry_scan_failure(self):
        client = get_test_client()
        client.get('/api/registry-scan/status', headers={'X-Disable-Caching': '1'})
        assert response.status_code == 500
        assert response.json()['detail'] == 'Invalid token'
