import pytest

from fastapi import FastAPI
from fastapi import Depends

from tests.conftest import TestBase

class TestQueueObservability(TestBase):

    async def test_queue_observability_status_endpoint(self, 
        client: FastAPI, 
        api_key: str = Depends(get_api_key)
    ):
        api_response = await self._get_response(client, '/api/queue-observability/status', 'GET', 
            api_key, 
            expected_status_code=200
        )
        self.assertEqual(api_response.json()['status'], 'OK')
        self.assertEqual(api_response.json()['message'], '')

    async def test_queue_observability_status_endpoint_no_api_key(self, 
        client: FastAPI
    ):
        api_response = await self._get_response(client, '/api/queue-observability/status', 'GET', 
            expected_status_code=401
        )
        self.assertEqual(api_response.status_code, 401)
