from fastapi import FastAPI
import pytest
from fastapi import status
from fastapi import Response
from fastapi import Request
import pytest
import os
import json
import numpy as np
from starlette import HTTPException
from tests.integration.util import create_test_api
from tests.integration.util import test_data

class TestObservabilityLakeAPI:

    def test_observability_lake_api_success(self):
        app = create_test_api(['api/observability_lake.py'])
        client = test_data.create_test_client(app)
        response = client.get('/api/observability-lake/status')
        assert response.status_code == 200

    def test_observability_lake_api_failure(self):
        app = create_test_api(['api/observability_lake.py'])
        client = test_data.create_test_client(app)
        client.get('/api/observability-lake/broken')
