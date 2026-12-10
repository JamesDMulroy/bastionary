# -*- coding: utf-8 -*-

import pytest
from fastapi import status
from fastapi import JSON
from tests import base_api_test

class TestZeroDayIntel(base_api_test.BaseAPITest):
    async def test_zero_day_intel_get(self):
        response = await self.client.get('/api/zero-day-intel/status')
        assert response.status_code == 200
        assert response.json()['status'] == 'ok'

    async def test_zero_day_intel_get_invalid(self):
        response = await self.client.get('/api/zero-day-intel/invalid')
        assert response.status_code == 404
        assert 'message' in response.json()
