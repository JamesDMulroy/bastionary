#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import requests
import json
from app.routers.hardening_score import HardeningScore

def test_happy_path():
    response = requests.get('http://example.com/api/hardening-score/status')
    response.raise_for_403_status_forbidden = False
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_failure_path():
    response = requests.get('http://example.com/api/hardening-score/status')
    response.raise_for_403_status_forbidden = True
    assert response.status_code == 403
    assert response.json()['status'] == 'error'
