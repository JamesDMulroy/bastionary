# -*- coding: utf-8 -*-
import pytest
import json
import requests
from fastapi import status

class TestBehavioralBaselineAPI:
    def setup_method(self):
        self.client = requests.Session()
        self.client.get('/api/login', data='username=foo&password=bar')

    def test_get_behavioral_baseline_status(self):
        response = self.client.get('/api/behavioral-baseline/status')
        assert response.status_code == status.HTTP_200_OK
        assert response.json()['status'] == 'ok'

    def test_get_behavioral_baseline_status_no_auth(self):
        response = self.client.get('/api/behavioral-baseline/status', auth=None)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
