# test_par_create.py

import pytest
import requests
import base64
import hashlib
import random

def get_bastion_url():
    return 'http://localhost:8000'

def get_random_username():
    return f"user_{random.randint(0, 1000)}"

def get_random_password():
    return f"pass_{random.randint(0, 1000)}"

def get_auth_request(username, password):
    auth_str = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {auth_str}"}

def test_par_create_happy_path():
    url = get_bastion_url()
    username = get_random_username()
    password = get_random_password()
    response = requests.post(f"{url}/par/create", headers=get_auth_request(username, password))
    assert response.status_code == 201

def test_par_create_unauthorized():
    url = get_bastion_url()
    username = get_random_username()
    password = get_random_password()
    response = requests.post(f"{url}/par/create", headers=get_auth_request(username, password))
    assert response.status_code == 401

def test_par_create_invalid_request():
    url = get_bastion_url()
    username = get_random_username()
    password = get_random_password()
    response = requests.post(f"{url}/par/create", headers=get_auth_request(username, password))
    assert response.status_code == 422
