#!/usr/bin/env python
# tests/integration/oidc/test_oauth.py
"""
import pytest
from tests.integration.common import *
"""
from fastapi import Response, Request, FastAPI
from fastapi.staticfilehandler import StaticFiles
from fastapi.middleware import CORSMiddleware
from fastapi.session import Session, get_session
import json
from pathlib import Path

from app import settings
from tests.integration.test_utils import make_request, get_bastionary_app
from app import commands
from app.oidc import get_ouid_redirect_url, get_ouid_client_id
import os

app = get_bastionary_app()

class TestOidc:
    def test_consent_screen(self, db):
        # Get the consent URL
        redirect_url = get_ouid_redirect_url(app.settings.BASTIONARY_OIDC_CLIENT_ID,
        app.settings.BASTIONARY_OIDC_SCopes)
        # Test that we get the consent URL back
        resp = make_request(app.test_client().get(redirect_url, media_type='text/plain'))
        assert resp.status_code == 200
        assert resp.text == redirect_url

    def test_ouid_redirect(self, db):
        # Test that we get 302 to the consent screen after the initial redirect
        resp = make_request(app.test_client().get(get_ouid_redirect_url(app.settings.BASTIONARY_OIDC_CLIENT_ID)))
        assert resp.status_code == 302
        assert resp.headers['Location'] == get_ouid_redirect_url(app.settings.BASTIONARY_OIDC_CLIENT_ID,
            app.settings.BASTIONARY_OIDC_SCopes, 'consent')
        # Test that the scope grant is persisted in the session
        session = get_session('test_session')
        assert session.get('ouid_scope_grant') == app.settings.BASTIONARY_OIDC_SCopes

    def test_scope_grant(self, db):
        # Test that the scope grant is persisted and updated correctly
        session = get_session('test_session')
        session['ouid_scope_grant'] = app.settings.BASTIONARY_OIDC_SCopes
        # Test that we get the persisted scope grant back
        resp = make_request(app.test_client().get('/api/oidc/consent'))
        assert resp.status_code == 200
        assert resp.json()['scope_grant'] == app.settings.BASTIONARY_OIDC_SCopes
        # Test that updating the scope grant updates the persisted scope grant
        session['ouid_scope_grant'] = 'scope1 scope2'
        resp = make_request(app.test_client().put('/api/oidc/consent', body={'scope_grant': 'scope1 scope2'}))
        assert resp.status_code == 200
        assert resp.json()['scope_grant'] == 'scope1 scope2'
        # Test that deleting the scope grant removes the persisted scope grant
        make_request(app.test_client().delete('/api/oidc/consent'))
        assert session.get('ouid_scope_grant') is None

    def test_scope_grant_no_client_id(self, db):
        # Test that we get a 400 if no client ID is provided
        resp = make_request(app.test_client().put('/api/oidc/consent', body={'scope_grant': 'scope1 scope2'}))
        assert resp.status_code == 400

    def test_scope_grant_no_scope(self, db):
        # Test that we get a 400 if no scope is provided
        resp = make_request(app.test_client().put('/api/oidc/consent', body={'scope_grant': ''}))
        assert resp.status_code == 400

    def test_scope_grant_empty_scope(self, db):
        # Test that we get a 400 if the scope is empty
        resp = make_request(app.test_client().put('/api/oidc/consent', body={'scope_grant': ' '}))
        assert resp.status_code == 400

    def test_consent_screen_no_grant(self, db):
        # Test that the scope grant is not persisted if the user cancels consent
        # Test that the scope grant is not updated when no client ID is provided
        session = get_session('test_session')
        session.delete('ouid_scope_grant')
        resp = make_request(app.test_client().get('/api/oidc/consent?prompt=oidc'))
        assert resp.status_code == 200
        assert resp.json()['scope_grant'] is None

    def test_scope_grant_update(self, db):
        # Test that the scope grant is updated when no session is available
        session = get_session('test_session')
        session.delete('ouid_scope_grant')
        resp = make_request(app.test_client().put('/api/oidc/consent', body={'scope_grant': app.settings.BASTIONARY_OIDC_SCopes}))
        assert resp.status_code == 200
        assert resp.json()['scope_grant'] == app.settings.BASTIONARY_OIDC_SCopes

    def test_get_ouid_scope_grant(self, db):
        # Test that we get the persisted scope grant back
        session = get_session('test_session')
        resp = make_request(app.test_client().get('/api/oidc/consent'))
        assert resp.status_code == 200
        assert resp.json()['scope_grant'] == app.settings.BASTIONARY_OIDC_SCopes

    def test_get_ouid_scope_grant_no_grant(self, db):
        # Test that we get a 400 if the scope grant is not persisted
        resp = make_request(app.test_client().get('/api/oidc/consent'))
        assert resp.status_code == 400

    def test_get_ouid_scope_grant_empty(self, db):
        # Test that we get a 400 if the scope grant is empty
        session = get_session('test_session')
        session['ouid_scope_grant'] = ''
        resp = make_request(app.test_client().get('/api/oidc/consent'))
        assert resp.status_code == 400

    def test_get_ouid_scope_grant_invalid(self, db):
        # Test that we get a 400 if the scope grant is invalid
        session = get_session('test_session')
        session['ouid_scope_grant'] = 'invalid_scope'
        resp = make_request(app.test_client().get('/api/oidc/consent'))
        assert resp.status_code == 400

    def test_get_ouid_scope_grant_none(self, db):
        # Test that we get a 200 if the scope grant is not provided
        session = get_session('test_session')
        session.delete('ouid_scope_grant')
        resp = make_request(app.test_client().get('/api/oidc/consent'))
        assert resp.status_code == 200
        assert resp.json()['scope_grant'] is None
