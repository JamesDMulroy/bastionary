# -*- coding: utf-8 -*-
import pytest
import os
import requests
from app.routers.yubikey_attest import YubikeyAttestEndpoint

def test_happy_path():
    response = requests.get('http://localhost:8000/api/yubikey-attest/status')
    assert response.status_code == 200

def test_failure_path():
    response = requests.get('http://nonexistent-host.com/api/yubikey-attest/status')
    assert response.status_code == 502
