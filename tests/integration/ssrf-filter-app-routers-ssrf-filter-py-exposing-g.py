import pytest
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import status
from fastapi import HTTPException
from fastapi import Request
from fastapi import HTTPException
import json
import responses
import responses
import responses
from app.routers.sshr_filter import SSRFFilter

app = FastAPI()

# Happy-path test
def test_get_status_success():
    client = responses.get('http://example.com/api/ssrf-filter/status')
    res = client.json()
    assert res['status'] == 'ok'

# Failure-path test
def test_get_status_failure():
    with pytest.raises(responses.exceptions.RequestException):
        client = responses.get('http://example.com/api/ssrf-filter/status')
        res = client.json()
        assert res['status'] == 'error'
