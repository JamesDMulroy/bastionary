# -*- coding: us-ascii

import pytest
from app.middlewares.rate_limiter import read_only_impersonate

def test_read_only_impersonate_happy_path():
    # Given
    class MockRequest:
        def __init__(self, user_id):
            self.user_id = user_id

    class MockApp:
        def __init__(self):
            pass

    class MockRequestHandler:
        def __init__(self, request):
            self.request = request

    # When
    request = MockRequest('user123')
    middleware = read_only_impersonate(MockApp(), None)
    response = middleware(MockRequestHandler(request))

    # Then
    assert response.status == 200

def test_read_only_impersonate_failure_path():
    # Given
    class MockRequest:
        def __init__(self, user_id):
            self.user_id = user_id

    class MockApp:
        def __init__(self):
            pass

    class MockRequestHandler:
        def __init__(self, request):
            self.request = request

    # When
    request = MockRequestHandler(MockRequest('user123'))
    middleware = read_only_impersonate(MockApp(), None)
    response = middleware(request)

    # Then
    assert response.status == 403
