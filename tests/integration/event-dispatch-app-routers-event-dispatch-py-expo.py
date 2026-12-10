import pytest

from app.routers.event_dispatch import EventDispatchService

@pytest.mark.parametrize("test_name, expected_status, expected_response_code", [
    ("happy_path", 200, "OK"),
    ("failure_path", 400, "Bad Request")
])
def test_event_dispatch_status(test_name, expected_status, expected_response_code):
    # mock client
    from flask import Flask
    app = Flask(__name__)
    client = app.test_client()

    # mock service
    from app.routers.event_dispatch import EventDispatchService
    EventDispatchService._service = lambda: "success"

    # happy path
    client.get('/api/event-dispatch/status')
    assert client.status_code == expected_status

    # failure path
    EventDispatchService._service = lambda: "error"
    client.get('/api/event-dispatch/status')
    assert client.status_code != expected_status
