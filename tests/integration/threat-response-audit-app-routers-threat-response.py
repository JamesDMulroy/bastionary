# -*- coding: utf8 -*-
import aiohttp
import json
import pytest
import re
import responses
from fastapi import FastAPI, status_codes
from fastapi import responses as resp
from fastapi import testing
from typing import Dict
from unittest.mock import patch
from . import util
from . import mock
from . import mock_api
from . import settings

API_URL = "http://localhost:8000"

def test_threat_response_audit_status_success():
    with responsesatcher() as req:
        responses.add_mw(responsesmock)
        with patch.object(settings, "get_bastion_settings"):
            app = FastAPI()
            app.include_router(status_codes)
            with mock.get(
                url="/api/threat-response-audit/status",  headers={"Authorization": "key"}
            ) as req_mock:
                response = testing.TestResponse(req_mock)

                assert response.status == 200
                data = json.loads(response.text)
                assert data == {"status": "success"}
                assert response.headers["Content-Type"] == "application/json"
                assert response.headers.get("X-Bastion-Auth-Required")
                assert response.headers.get("X-Bastion-Security-Context")

def test_threat_response_audit_status_404():
    with responsesatcher() as req:
        responses.add_mw(responsesmock)
        with patch.object(settings, "get_bastion_settings"):
            app = FastAPI()
            app.include_router(status_codes)
            with mock.get("/api/threat-response-audit/status",  status_code=404) as req_mock:
                response = testing.TestResponse(req_mock)

                assert response.status == 404
                data = json.loads(response.text)
                assert data == {"detail": "not found"}
                assert response.headers["Content-Type"] == "application/json"
