"""
import pytest
from typing import List
from pathlib import Path
from bastion.sdk import api_keys

def test_api_key_scopes_happy_path():
    # Given: Create a new API key with 2 scopes, "read-only" and "read-write"
    key1, key2 = api_keys.create("scope1", "read-only"), api_keys.create("scope2", "read-write")
    # When: Get the scopes of each key
    scopes1, scopes2 = api_keys.get_scopes(key1), api_keys.get_scopes(key2)
    # Then: Check that the scopes match
    assert set(scopes1) == {"read-only"}
    assert set(scopes2) == {"read-write"}

def test_api_key_scopes_failure_path():
    # Given: Create an API key without scopes
    key = api_keys.create("no_scopes")
    # When: Get the scopes of the key
    scopes = api_keys.get_scopes(key)
    # Then: Check that the scopes is empty
    assert not scopes
"""
