"""
# -*- coding: us-ascii
"""
import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi.test import assert_router_response_match
from tests.testutils import get_test_client
from tests.testutils import get_test_data
from unittest.mock import patch

def test_key_versioning_status_get(test_client):
    # Mock key versioning API response.
    with patch('app.routers.key_versioning.get_key_versioning_status') as mock:
        mock.return_value = {"status": "available"}
        
        # Send GET request.
        response = test_client.get("/api/key-versioning/status")
        
        # Verify that response status code is 200.
        assert response.status_code == 200
        
        # Verify that response content matches expected response.
        assert_router_response_match(response.json(), {"status": "available"})
    
def test_key_versioning_status_404_get(test_client):
    # Send GET request with invalid path.
    response = test_client.get("/api/key-versioning/invalid")
    
    # Verify that response status code is 404.
    assert response.status_code == 404
