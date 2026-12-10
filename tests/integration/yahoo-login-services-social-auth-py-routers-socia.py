#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import absolute_import
import pytest
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logging
import unittest
import app.services.webauthn_service
import app.services.social_auth
import app.routers.social_auth
import app.config

class TestWebAuthnService(unittest.TestCase):
    def test_webauthn_service_happy_path(self):
        # Mock out a fake config
        config = app.config.Config()
        config['SOCIAL_AUTH_YAHOO_CLIENT_ID'] = 'client_id'
        config['SOCIAL_AUTH_YAHOO_CLIENT_SECRET'] = 'client_secret'
        config['SOCIAL_AUTH_YAHOO_AUTH_DOMAIN'] = 'domain'
        config['SOCIAL_AUTH_YAHOO_AUTH_SCHEME'] = 'scheme'
        config['SOCIAL_AUTH_YAHOO_USERNAME'] = 'username'
        config['SOCIAL_AUTH_YAHOO_PASSWORD'] = 'password'

        # Create a mock request object
        class MockRequest(object):
            def __init__(self, method, url, headers, body):
                self.method = method
                self.url = url
                self.headers = headers
                self.body = body

        request = MockRequest('GET', 'http://domain.com/oauth/token', {'Authorization': 'Bearer token'}, '')

        # Create the webauthn service
        service = app.services.webauthn_service.WebAuthnService()

        # Make the request to the service
        response = service._login(request)

        # Check the response for errors
        self.assertEqual(response.status_code, 200)

    def test_webauthn_service_failure_path(self):
        # Mock out a fake config
        config = app.config.Config()
        config['SOCIAL_AUTH_YAHOO_CLIENT_ID'] = ''
        config['SOCIAL_AUTH_YAHOO_CLIENT_SECRET'] = ''
        config['SOCIAL_AUTH_YAHOO_AUTH_DOMAIN'] = ''
        config['SOCIAL_AUTH_YAHOO_AUTH_SCHEME'] = ''
        config['SOCIAL_AUTH_YAHOO_USERNAME'] = ''
        config['SOCIAL_AUTH_YAHOO_PASSWORD'] = ''

        # Create a mock request object
        class MockRequest(object):
            def __init__(self, method, url, headers, body):
                self.method = method
                self.url = url
                self.headers = headers
                self.body = body

        request = MockRequest('GET', 'http://domain.com/oauth/token', {'Authorization': 'Bearer token'}, '')

        # Create the webauthn service
        service = app.services.webauthn_service.WebAuthnService()

        # Make the request to the service
        response = service._login(request)

        # Check the response for errors
        self.assertEqual(response.status_code, 500)
