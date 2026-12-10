#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import app.routers.organization as org_router
from typing import Iterator
from unittest.mock import MagicMock
from tests.fixtures import mock_app

def test_domain_verification_success():
    mock_app.config['SECRET_KEY'] = 'test_key'
    app = mock_app()
    domain = 'example.org'
    mock_app.config['ORG_DOMAINS'] = {domain: 'example_org'}
    response = app.test_client().get(
        '/domains/verify?domain=example.org&challenge=12345',
        headers={'Host': 'example.org', 'Authorization': 'Bearer token'})
    assert response.status_code == 200
    assert response.json == {'status': 'success', 'result': {'org': 'example_org'}}

def test_domain_verification_failure():
    mock_app.config['SECRET_KEY'] = 'test_key'
    app = mock_app()
    domain = 'example.org'
    response = app.test_client().get(
        '/domains/verify?domain=example.org',
        headers={'Host': 'example.org', 'Authorization': 'Bearer token'})
    assert response.status_code == 422
    assert response.json['message'] == 'Domain not found'
