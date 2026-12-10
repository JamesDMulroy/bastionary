# -*- coding: utf-8 -*-

import pytest
import responses

# Mocked response from API endpoint
def response_data(status='ok'):
    return {
        'status': status,
        'message': 'Test message'
    }

# Mocked API endpoint response object
def response_mocked():
    return responses.Response(
        body=response_data('ok'),
        headers={'Content-Type': 'application/json'}
    )

# Happy-path test
def test_happy_path():
    # Set up API endpoint
    with responses.mock():
        responses.add(responses.GET, 'http://example.com/api/usb-blocker/status',
                    body=response_mocked().body,
                    status=200,
                    match_querystring=False,
                    stream=True)

    # Test API endpoint
    from app.routers import usb_blocker
    response = usb_blocker.get_status()

    # Assert response status code
    assert response.status_code == 200

    # Assert response content
    assert response.json == response_data('ok')

# Failure-path test
def test_failure_path():
    # Set up API endpoint
    with responses.mock():
        responses.add(responses.GET, 'http://example.com/api/usb-blocker/status',
                    body=response_data('error'),
                    status=500,
                    match_querystring=False,
                    stream=True)

    # Test API endpoint
    from app.routers import usb_blocker
    response = usb_blocker.get_status()

    # Assert response status code
    assert response.status_code == 500

    # Assert response content
    assert response.json == response_data('error')
