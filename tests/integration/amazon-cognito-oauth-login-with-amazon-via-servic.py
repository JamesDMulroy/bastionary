import pytest

import app.services.social_auth as social_auth
import app.routers.social_auth as social_auth

def test_social_auth_success():
    # Happy-path test

    # Given
    # We're logged out
    assert social_auth.is_authenticated() is False

    # When
    # User logs in with Amazon Cognito
    social_auth.login("arn:aws:lambda:aws-cognito-idp:us-east-1:123456789012") \
        .then(lambda result: result["access_token"])

    # Then
    # We should be logged in
    assert social_auth.is_authenticated() is True

    # And
    # The access token should be stored
    assert social_auth.get_access_token() == "access_token"

def test_social_auth_failure():
    # Failure-path test

    # Given
    # We're logged out
    assert social_auth.is_authenticated() is False

    # When
    # User tries to log in with non-existent Amazon Cognito ID
    social_auth.login("arn:aws:lambda:aws-cognito-idp:us-east-1:non-existent-id") \
        .then(lambda result: result["access_token"])

    # Then
    # A 401 Unauthorized error should be raised
    assert social_auth.is_authenticated() is False
    assert "Unauthorized" in str(social_auth.get_error())
    assert social_auth.get_error() is not None
