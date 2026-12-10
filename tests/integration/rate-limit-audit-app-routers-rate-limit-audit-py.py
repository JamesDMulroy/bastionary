# -*- coding: utf-8 -*-

from typing import Dict, List

import pytest
import requests
import json
import time

from app.routers.rate_limit_audit import RateLimitAudit

def get_response(url: str, params: Dict[str, str]) -> Dict[str, str]:
    resp = requests.get(url, params=params)
    return json.loads(resp.content)

def test_rate_limit_audit_success():
    url = "http://localhost/api/rate-limit-audit/status"
    params = {"user_id": "12345"}
    response = get_response(url, params)
    assert 'rate_limit_audit_status' in response

def test_rate_limit_audit_failure():
    url = "http://localhost/api/rate-limit-audit/status"
    params = {"user_id": "123456789"}
    response = get_response(url, params)
    assert 'reason' in response
