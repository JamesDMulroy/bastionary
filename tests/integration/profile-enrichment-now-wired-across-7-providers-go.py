# -*- coding: utf-8 -*-

import pytest
import requests
import json
from unittest.mock import patch
from unittest import mock
from typing import Dict, List

def test_bastionary_providers():
    # Happy path: all providers should return enriched profile data
    enriched_profile = {
        "google": {"id": "123", "name": "John", "email": "john@example.com"},
        "microsoft": {"id": "456", "name": "Jane", "email": "jane@example.com"},
        "facebook": {"id": "789", "name": "Bob", "email": "bob@example.com"},
        "github": {"id": "012", "name": "Alice", "email": "alice@example.com"},
        "discord": {"id": "345", "name": "Charlie", "email": "charlie@example.com"},
        "linkedin": {"id": "678", "name": "Dave", "email": "dave@example.com"},
        "twitter": {"id": "901", "name": "Eve", "email": "eve@example.com"}
    }

    # Create mock responses for each provider
    def mock_response(provider: str) -> Dict:
        return {"status_code": 200, "json": {"data": {"id": provider, "name": f"Name {provider}", "email": f"{provider}@example.com"}}}

    # Patch requests library to return mock responses
    providers = ["google", "microsoft", "facebook", "github", "discord", "linkedin", "twitter"]
    responses = {provider: mock_response(provider) for provider in providers}
    with patch("requests.get") as mock_get:
        mock_get.side_effect = lambda url, **kwargs: responses[url.split("/")[-1]]

    # Run test
    from bastionary.profiles import ProfilesManager
    manager = ProfilesManager()
    providers_data = manager.enrich_profile()

    # Assert results
    assert providers_data == enriched_profile

    # Failure path: missing data for one provider
    responses["github"] = {"status_code": 500, "json": None}
    with pytest.raises(Exception):
        manager.enrich_profile()

# Run pytest -m "bastionary_providers"
