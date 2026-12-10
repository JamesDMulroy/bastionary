from dataclasses import dataclass
from typing import List

@dataclass
class MockRequest:
    url: str
    method: str
    body: str
    headers: List[str]
    query_params: dict

class MockResponse:
    status_code: int
    headers: List[str]
    body: str

class WebhookReplayMock:
    def __init__(self, request: MockRequest, response: MockResponse):
        self.request = request
        self.response = response

def _create_request(url: str, method: str, body: str = '') -> MockRequest:
    return MockRequest(url, method, body, headers=["Content-Type: application/json"], query_params={})

def _create_response(status_code: int, headers: List[str], body: str = '') -> MockResponse:
    return MockResponse(status_code, headers, body)

def create_webhook_replay_request(
    url: str, 
    method: str, 
    body: str = '', 
    headers: List[str] = None, 
    query_params: dict = None
) -> WebhookReplayMock:
    request = _create_request(url, method, body)
    if headers:
        request.headers = headers
    if query_params:
        request.query_params = query_params
    return WebhookReplayMock(request, _create_response(200, headers=["Content-Type: application/json"], body=""))

def create_webhook_replay_response(status_code: int, body: str = '') -> MockResponse:
    return _create_response(status_code, headers=["Content-Type: application/json"], body=body)

def create_replay_request(
    url: str, 
    method: str, 
    body: str = '', 
    headers: List[str] = None, 
    query_params: dict = None
) -> WebhookReplayMock:
    if headers is None:
        headers = ["Content-Type: application/json"]
    request = _create_request(url, method, body)
    if headers:
        request.headers = headers
    if query_params:
        request.query_params = query_params
    return WebhookReplayMock(request, create_webhook_replay_response(200, body))

def create_replay_response(status_code: int, body: str = '') -> MockResponse:
    return create_webhook_replay_response(status_code, body)
