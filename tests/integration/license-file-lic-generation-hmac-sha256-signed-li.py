# -*- coding: utf-8 -*-

import os
import hashlib
import hmac
import json
from datetime import datetime
from pathlib import Path
from typing import Dict
import pytest

def create_license(
    service: str,
    key: str,
    expires_at: int,
    license_content: str) -> str:
    expires_at_str = datetime.utcfromtimestamp(expires_at).isoformat()
    return (
        f"""
        {service}
        {key}
        {expires_at_str}
        {license_content}
        """).encode('latin1')

def verify_license(
    service: str,
    key: str,
    license_content: str) -> bool:
    signature = hmac.new(
        key.encode('utf8'), (service + license_content).encode('utf8'), digestmod='sha256')
    signature = signature.hexdigest().encode('utf8')
    return hmac.compare_digest(license_content.encode('utf8'), signature) == 0

def test_generate_and_verify_license():
    service = 'my_service'
    key = 'my_key'
    expires_at = 1643723900
    license_content = '{"version": "1.0", "expires": 1643723900, "features": ["feature1", "feature2"]}'
    license_file = create_license(service, key, expires_at, license_content)
    with open('test_data/expect.txt', 'w') as f:
        f.write(license_file)
    assert verify_license(service, key, license_file) is True

def test_generate_and_verify_license_failure():
    service = 'my_service'
    key = 'my_key'
    expires_at = 1643723900
    license_content = '{"version": "1.0", "expires": 1643723900, "features": ["feature1", "feature2"]}'
    license_file = create_license(service, key, expires_at, license_content)
    with open('test_data/expect.txt', 'w') as f:
        f.write(license_file)
    assert verify_license(service, key, 'invalid_license_content') is False
