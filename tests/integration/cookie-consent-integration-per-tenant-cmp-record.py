# -*- coding: utf-8

import pytest

import requests
import json

from app.routers import cookie_consent

TEST_URL = 'http://localhost:8000/api/consent/cookies/script.js'

def test_cookie_consent_success():
    resp = requests.put(
        TEST_URL,
        data='{"consent": "1", "domain": "example.com"}',
        headers={'Content-Type': 'application/json'}
    )
    assert resp.status_code == 200
    assert resp.json() == {"message": "success"}

def test_cookie_consent_failure():
    resp = requests.put(
        TEST_URL,
        data='{"consent": "1", "domain": "example.com"}',
        headers={'Content-Type': 'application/json'}
    )
    resp = requests.get(TEST_URL)
    assert resp.json() == {"consent": "1", "domain": "example.com"}
