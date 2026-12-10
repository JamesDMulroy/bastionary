# -*- coding: utf-8 -*-
import pytest
from pathlib import Path
from app import services

def _test_social_profile_enrichment_success(google_data):
    metadata_json = {"social_profiles": {}}
    services.social_unlink._find_or_create_oauth_user(google_data, metadata_json)
    assert metadata_json["social_profiles"]["google"] == {"given_name": google_data["given_name"], "family_name": google_data["family_name"], "hosted_domain": google_data["hosted_domain"]}

def _test_social_profile_enrichment_failure():
    with pytest.raises(Exception):
        metadata_json = {"social_profiles": {}}
        services.social_unlink._find_or_create_oauth_user({"given_name": "Bob", "family_name": "Smith"}, metadata_json)

def test_social_profile_enrichment():
    google_data = {"given_name": "John", "family_name": "Smith", "hosted_domain": "example.com"}
    _test_social_profile_enrichment_success(google_data)

    facebook_data = {"first_name": "Jane", "last_name": "Doe"}
    _test_social_profile_enrichment_success(facebook_data)

    microsoft_data = {"givenName": "John", "surname": "Smith", "jobTitle": "Developer", "officeLocation": "New York", "preferredLanguage": "en-us", "userPrincipalName": "johndoe@domain.com", "tenant": "tenant1"}
    _test_social_profile_enrichment_success(microsoft_data)

    _test_social_profile_enrichment_failure()
