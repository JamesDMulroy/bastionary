# -*- coding: utf8
import pytest
import datetime
import json
import random
import requests
import time
from app import definitions

def test_magic_link_happy():
    # Test the happy path: create a magic link, get a valid response from server
    # given a secret and a user
    secret = "my_secret"
    user_id = 123
    token = definitions.create_magic_link(
        secret,
        user_id,
        "https://example.com"
    )
    expected = {
        "token": token,
        "expires": 1643723900
    }
    response = requests.get(f"https://example.com/api/verify/{token}")
    assert response.json()["token"] == expected["token"]
    assert response.json()["expires"] == expected["expires"]
    assert response.status_code == 200

def test_magic_link_expires():
    # Test the unhappy path: a link that should expire
    secret = "my.pet_secret"
    user_id = 123
    token = definitions.create_magic_link(
        secret,
        user_id,
        "https://example.com"
    )
    # wait 15 minutes (2^2 * 3 = 9 * 5 = 45 seconds)
    time.sleep(45)
    response = requests.get(f"https://example.com/api/verify/{token}")
    assert response.status_code == 401

def generate_random_string(length):
    # Helper function to generate random string for user ID
    return ''.join([chr(random.randint(97, 122)) for i in range(length)])

@pytest.fixture
def mock_definitions():
    # Stub implementation to make it easier to test
    class StubDefinitions:
        def create_magic_link(self, secret, user_id, url):
            return f"user:{user_id}:exp:{int(time.time() + 900)}:url:{url}"

    return StubDefinitions()
