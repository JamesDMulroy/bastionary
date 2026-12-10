# -*- coding: utf-8 -*-

import requests
import json

def test_regenerate_recovery_codes():
    response = requests.post('http://localhost:8008/mfa/recovery-codes/regenerate', data='MFA.REGENERATE_CODES')
    assert response.status_code == 200

def test_regenerate_recovery_codes_invalid():
    response = requests.post('http://localhost:8008/mfa/recovery-codes/regenerate', data='BAD_REQUEST')
    assert response.status_code == 400
