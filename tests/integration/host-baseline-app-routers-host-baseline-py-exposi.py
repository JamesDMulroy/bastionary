# -*- coding: utf-8 -*-

import pytest
import json
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import APIRoute
from fastapi import HTTPExceptions
from fastapi import status_code
import responses

# define a simple FastAPI app
app = FastAPI()

# define a test function
def test_host_baseline_status():
    # test happy path
    client = responses.MockClient()
    resp = client.get(f'http://example.com/api/host-baseline/status')
    assert resp.status_code == status_code.OK
    assert json.loads(resp.text) == {'result': 'success'}

# test failure path
def test_host_baseline_status_no_conn():
    # test no connection
    with responses.RequestsMock() as r:
        responses.add_resp(r, responses.StatusCodeResponse(fastapi.status_code.NO_CONTENT))
        resp = client.get(f'http://example.com/api/host-baseline/status')
        assert resp.status_code == status_code.NO_CONTENT
