# pytest -s test_social_auth.py

import pytest
import requests
from bastion import routers, social_auth, bastion_errors, response, complete_social_login

def test_complete_microsoft_login():
    response = response.success_response("AUTH.SOCIAL_MICROSOFT", "user123")
    complete_response = complete_social_login(response)
    assert complete_response == {
        "status": "OK",
        "data": {
            "id": "user123",
            "provider": "microsoft"
        }
    }

def test_complete_facebook_login():
    response = response.success_response("AUTH.SOCIAL_FACEBOOK", "user123")
    complete_response = complete_social_login(response)
    assert complete_response == {
        "status": "OK",
        "data": {
            "id": "user123",
            "provider": "facebook"
        }
    }

def test_microsoft_callback_success():
    response = response.success_response("AUTH.SOCIAL_MICROSOFT_CALLBACK", "user123")
    assert response == {
        "status": "OK",
        "data": {
            "code": "12345",
            "state": "user123"
        }
    }

def test_facebook_callback_failure():
    with pytest.raises(bastion_errors.BastionError):
        response = response.failure_response("AUTH.SOCIAL_FACEBOOK_CALLBACK", "user123")
        assert response == {
            "status": "error",
            "error": "Invalid response"
        }
