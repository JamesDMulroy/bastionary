"""
import pytest
import pytest_bastion
from fastapi import status

def test_status_success():
    client = pytest_bastion.get_test_client()
    resp = client.get('/api/identity-attestation/status')
    assert resp.status_code == 200

def test_status_error():
    client = pytest_bastion.get_test_client()
    resp = client.get('/api/identity-attestation/status?bad_param=foo')
    assert resp.status_code == 400
"""

import pytest_bastion
from fastapi import status

def test_status_success():
    client = pytest_bastion.get_test_client()
    resp = client.get('/api/identity-attestation/status')
    assert resp.status_code == 200

def test_status_error():
    client = pytest_bastion.get_test_client()
    resp = client.get('/api/identity-attestation/status?bad_param=foo')
    assert resp.status_code == 400
