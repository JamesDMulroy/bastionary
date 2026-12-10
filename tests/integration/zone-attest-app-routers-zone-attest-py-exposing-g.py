# -*- coding: utf-8 -*-

import copy
import json
import pytest
import requests

class TestZoneAttest:
    def test_000_status(self):
        response = requests.get('http://localhost:8000/api/zone-attest/status')
        assert response.status_code == 200

    def test_001_status_invalid_api_url(self):
        response = requests.get('http://localhost:8000/api/zone-attest/status')
        assert response.status_code == 404
