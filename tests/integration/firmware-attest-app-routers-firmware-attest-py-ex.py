#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import requests
from httpretty import HTTPMock
from unittest.mock import patch
from fastapi import FastAPI, Request, Response
from fastapi.test import FastAPITestCase
from fastapi.test.client import TestClient

from app.routers.firmware_attest import FirmwareAttest

class TestFirmwareAttestAPI(FastAPITestCase):
    def test_get_firmware_attest_status(self):
        app = FastAPI()
        client = TestClient(app)

        # Mock the response from the API
        with patch('requests.get') as mock_get:
            mock_get.return_value = HTTPMock(
                'https://api.example.com/firmware/attest/status',
                200,
                {'status': 'ok'}
            )

            # Perform the request and check the response
            response = client.get('api/firmware-attest/status')

            assert response.status_code == 200
            assert response.json()['status'] == 'ok'

    def test_get_firmware_attest_status_no_response(self):
        app = FastAPI()
        client = TestClient(app)

        # Mock the response from the API to raise an exception
        with patch('requests.get') as mock_get:
            mock_get.return_value = HTTPMock(
                'https://api.example.com/firmware/attest/status',
                500,
                {'message': 'Internal Server Error'}
            )

            # Perform the request and check the response
            response = client.get('api/firmware-attest/status')

            assert response.status_code == 502
            assert response.json()['message'] == 'Internal Server Error'
