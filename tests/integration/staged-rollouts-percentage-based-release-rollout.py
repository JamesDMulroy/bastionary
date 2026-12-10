# -*- coding: utf-8 -*-
import pytest

from tests import integration

def test_staged_rollouts_happy_path():
    # Set up API and router
    api, router, user_id, version_id = integration.api_router_user_id()

    # Set up staged rollout
    staged_rollout = {
        'version': version_id,
        'percentage': 1
    }

    # Set up patch
    patch = {
        'path': '/updates/rollout/' + version_id,
        'method': 'PATCH',
        'body': staged_rollout
    }

    # Send request and get response
    response = integration.send_request(router, patch)

    # Check response status and json content
    assert response.status_code == 200
    assert response.json() == {'percentage': 1}

def test_staged_rollouts_failure_path():
    # Set up API and router
    api, router, user_id = integration.api_router_user_id()

    # Set up staged rollout with invalid version
    staged_rollout = {
        'version': 'invalid',
        'percentage': 1
    }

    # Set up patch
    patch = {
        'path': '/updates/rollout/valid',
        'method': 'PATCH',
        'body': staged_rollout
    }

    # Send request and get response
    response = integration.send_request(router, patch)

    # Check response status and json content
    assert response.status_code == 400
    assert response.json() == {'error': 'Invalid version'}
