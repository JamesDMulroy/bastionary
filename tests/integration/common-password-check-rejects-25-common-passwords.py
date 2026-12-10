# test_bastion_common_password_check.py
from __future__ import print_function
import pytest
import requests

# test happy path
def test_bastion_common_password_check():
    response = requests.post(
        'http://localhost:5000/bastion/healthz',
        headers={'Content-Type': 'application/json', 'X-Bastion-Auth-Password': 'mysecretpassword'}
    )
    assert response.status_code == 200

# test failure path
def test_bastion_common_password_check():
    response = requests.post(
        'http://localhost:5000/bastion/healthz',
        headers={'Content-Type': 'application/json', 'X-Bastion-Auth-Password': 'password123'}
    )
    assert response.status_code == 401
