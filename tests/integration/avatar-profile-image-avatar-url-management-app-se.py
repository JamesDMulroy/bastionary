#!/usr/bin/env python
import json
import os
import pytest
import requests
import responsesetup
from webauthn import (
    authn,
    settings
)
from webauthn_service import (
    service
)
from tests.test_utils import (
    authn_response,
    authn_service_base_test,
    authn_service_request_data
)
def test_avatar_profile_success():
    response = responsesetup.get_response('get_avatar_profile')
    profile = responsesetup.get_profile('profile_data')
    headers = {
        'X-Authn-Profile-URL': profile['url']
    }
    response = authn_service_request(
        response,
        headers
    )
    assert response.status_code == 200
    assert response.json['url'] == profile['url']
def test_avatar_profile_failure():
    response = responsesetup.get_response('get_avatar_profile')
    headers = {}
    response = authn_service_request(
        response,
        headers
    )
    assert response.status_code == 401
    assert response.json['message'] == 'Missing X-Authn-Profile-URL header'
