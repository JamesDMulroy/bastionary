#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import requests
from app import api

class TestAdminDashboardUI:
    def test_happy_path(self):
        resp = requests.post(
            'http://localhost:8080/v1/api/feature/toggle/1/active',
            headers={'Content-Type': 'application/json'},
            data={'data': '{"cmd": "toggle", "id": 1}'})

        assert resp.status_code == 200

    def test_failure_path(self):
        resp = requests.post(
            'http://localhost:8080/v1/api/feature/toggle/999/active',
            headers={'Content-Type': 'application/json'},
            data={'data': '{"cmd": "toggle", "id": 999}'})

        assert resp.status_code != 200
