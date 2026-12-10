#!/usr/bin/env python
# import pytest
import requests
import json
from pathlib import Path
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import FastAPI
import json
from typing import List

class TestWatermark:
    def test_get_watermark_status_success(self):
        # Create a test client
        client = TestClient(app=FastAPI())
        # Define a test request
        request = Request(url="/api/watermark/status")
        # Test the request
        response = client.get(request)
        # Check the response status code
        assert response.status_code == 200
        # Check the response body
        assert response.json() == {"status": "OK"}

    def test_get_watermark_status_failure(self):
        # Create a test client
        client = TestClient(app=FastAPI())
        # Define a test request
        request = Request(url="/api/watermark/status")
        # Test the request
        response = client.get(request)
        # Check the response status code
        assert response.status_code == 404
        # Check the response body
        assert response.json()["error"] == "Watermark not found"
