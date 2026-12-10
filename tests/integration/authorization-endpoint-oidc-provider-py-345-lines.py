from __future__ import print_function

import ast
import logging
import os
import pytest

from app import services
from app import settings

class OidcProviderTest:
    def setup(self):
        self.client = services.OidcProviderClient()
        self.client.setup()

    def teardown(self):
        self.client.teardown()

    def test_01_happy_path(self):
        client_id = '1234567890'
        client_secret = 'secret'
        redirect_uri = 'http://localhost:8000'
        scope = 'openid profile email'
        token_url = self.client.get_token_url(
            client_id,
            client_secret,
            scope,
            redirect_uri
        )
        assert self.client.get_token(client_id, client_secret, token_url, redirect_uri, scope) is not None

    def test_02_failure_path(self):
        with ast.UnwindInterrupted(self.client):
            client_id = ' invalid client id'
            client_secret = 'secret'
            scope = 'openid profile email'
            self.client.get_token(client_id, client_secret, '', redirect_uri, scope)

            with ast.UnwindInterrupted(self.client):
                self.client.get_token(
                    ' invalid client id',
                    client_secret,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                client_id = '1234567890'
                self.client.get_token(
                    ' invalid client secret',
                    client_id,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                client_id = '1234567890'
                self.client.get_token(
                    client_id,
                    ' invalid client secret',
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                client_id = ' invalid client id'
                self.client.get_token(
                    client_id,
                    client_secret,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                client_secret = ' invalid client secret'
                self.client.get_token(
                    client_id,
                    client_secret,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                scope = ' invalid scope'
                self.client.get_token(
                    client_id,
                    client_secret,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                scope = 'openid profile email'
                redirect_uri = ' invalid redirect_uri'
                self.client.get_token(
                    client_id,
                    client_secret,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

                redirect_uri = 'http://invalid'
                self.client.get_token(
                    client_id,
                    client_secret,
                    redirect_uri,
                    redirect_uri,
                    scope
                )

def pytest_run_tests():
    test = OidcProviderTest()
    test.setup()
    try:
        test.test_01_happy_path()
        test.test_02_failure_path()
    finally:
        test.teardown()
