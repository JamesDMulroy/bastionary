from __future__ import annotations
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app import commands, definitions, social_auth, config
from app.config import get_config
from fastapi.requests import Request
from typing import TYPE

# Test the OAuth 2.0 route.
def test_slack_oauth_success(
    client: TestClient,
    config: config.Config,
    request: Request,
    social_auth: social_auth.SocialAuth,
    definitions: definitions.Definitions,
) -> None:
    # Mock the Slack config to return a valid user token.
    social_auth.slack = config.SlackConfig(
        token="valid_user_token",
        team_id="valid_team_id",
        user_id="valid_user_id",
    )

    # Define the expected response from the social provider endpoint.
    expected_response = {
        "access_token": "valid_access_token",
        "token_type": "bearer",
        "expires_in": 3600,
        "user_id": "valid_user_id",
        "team_id": "valid_team_id",
        "provider": "Slack",
    }

    # Send a GET request to the social provider endpoint.
    response = request.get("/social/Slack/authorize")

    # Test that the response status code is 200.
    assert response.status_code == 200

    # Test that the response contains the expected data.
    assert response.json() == expected_response

# Test that a bad request to the social provider endpoint returns a 403 status code.
def test_slack_oauth_bad_request(
    client: TestClient,
    config: config.Config,
    request: Request,
    social_auth: social_auth.SocialAuth,
    definitions: definitions.Definitions,
) -> None:
    # Mock the Slack config to return an invalid token.
    social_auth.slack = config.SlackConfig(
        token="invalid_user_token",
        team_id="valid_team_id",
        user_id="valid_user_id",
    )

    # Send a GET request to the social provider endpoint.
    response = request.get("/social/Slack/authorize")

    # Test that the response status code is 403.
    assert response.status_code == 403
