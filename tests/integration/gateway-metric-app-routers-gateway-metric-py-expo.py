#!/usr/bin/env  # -*- coding: utf-8 -*-

import logging

import pytest
import requests
import json

# Define a mock API response for the gateway metric endpoint
GATEWAY_METRIC_SUCCESS_RESPONSE = {
    "status": "ok"
}

# Define a mock API response for the gateway metric endpoint with an error
GATEWAY_METRIC_ERROR_RESPONSE = {
    "status": "error",
    "message": "Error message from API"
}

# Define a test class for the gateway metric endpoint
class TestGatewayMetricAPI:
    def test_gateway_metric_success(self):
        # Define the URL for the API endpoint
        url = "http://localhost:8000/api/gateway-metric/status"

        # Send a GET request to the API endpoint
        response = requests.get(url)

        # Check the status code of the response
        assert response.status_code == 200

        # Check the JSON response content
        assert response.json() == GATEWAY_METRIC_SUCCESS_RESPONSE

    def test_gateway_metric_error(self):
        # Define the URL for the API endpoint
        url = "http://localhost:8000/api/gateway-metric/status"

        # Send a GET request to the API endpoint with an error status code
        response = requests.get(url, stream=True)

        # Check the status code of the response
        assert response.status_code == 500

        # Check the JSON response content
        assert response.json() == GATEWAY_METRIC_ERROR_RESPONSE
