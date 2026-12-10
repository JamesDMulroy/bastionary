#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Tests for ldap_replicate.py
"""

import ldap_replicate
from tests import app  # pylint: disable=unused-import
from tests import helpers  # pylint: disable=unused-import

def test_ldap_replicate_status():
    client = app.test_client()
    response = client.get('/api/ldap-replicate/status')
    assert response.status_code == 200
    assert response.json == {'status': 'active'}

def test_ldap_replicate_status_unauthenticated():
    client = app.test_client()
    client._request.headers['X-Auth-Token'] = ''
    response = client.get('/api/ldap-replicate/status')
    assert response.status_code == 401
    assert response.json == {'error': 'unauthorized', 'description': 'No auth token provided'}
