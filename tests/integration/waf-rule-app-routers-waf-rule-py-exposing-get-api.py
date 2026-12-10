# -*- coding: utf-8 -*-

import json
import requests
from wai.common import Configuration
from wai.conventions import WAFConventions
from wai.conventions import WAFRuleStatus
from wai.conventions import WAFRuleStatusEnum
from wai.waf.rule import WAFRule
from wai.waf.rule import app
from wai.waf.rule import api

def test_waf_rule_status():
    url = "http://localhost:8000/api/waf-rule/status"
    with requests.get(url) as response:
        assert response.status_code == 200
        assert response.json() == {
            'status': 'ok',
            'version': '0.1.0',
            'message': 'WAF rules status'
        }

def test_waf_rule_status_unhappy_path():
    url = "http://localhost:8000/api/waf-rule/status"
    with requests.get(url, timeout=0.01) as response:
        assert response.status_code == 408 # Request Timeout
        assert response.json() == {
            'status': 'error',
            'error': 'Request timed out'
        }
