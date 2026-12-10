# -*- coding: utf-8 -*-
from __future__ import print_function

import requests
import json
import pytest

class WatchRuntimeTest:
    def __init__(self):
        self.api_url = 'http://example.com/api'
        self.headers = {'Accept': 'application/json'}

    def test_watch_runtime_status_success(self):
        response = requests.get(f'{self.api_url}/api/watch-runtime/status', headers=self.headers)
        assert response.status_code == 200
        assert response.json()['status'] == 'OK'

    def test_watch_runtime_status_failure(self):
        response = requests.get(f'{self.api_url}/api/watch-runtime/invalid-status', headers=self.headers)
        assert response.status_code == 404
        assert response.json()['error'] == 'Invalid status endpoint'

def test_watch_runtime_status():
    test = WatchRuntimeTest()
    test.test_watch_runtime_status_success()
    test.test_watch_runtime_status_failure()
