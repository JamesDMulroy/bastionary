# -*- coding: utf-8 -*-

from __future__ import absolute_import

import requests

import pytest

from tests.testutils import get_server

from tests.testutils import make_get_request

def test_get_ope_eval_status_success(get_server):
    server = get_server()

    url = 'http://localhost:5000/api/opa-eval/status'
    response = make_get_request(url)

    assert response.status_code == 200

def test_get_ope_eval_status_error(get_server):
    server = get_server(status_code=500)

    url = 'http://localhost:5000/api/opa-eval/status'
    response = make_get_request(url)

    assert response.status_code == 500
