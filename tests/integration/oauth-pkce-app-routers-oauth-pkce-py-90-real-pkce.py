# -*- coding: utf-8 -*-

import base64
import hmac
import hashlib
import json
import os
import pytest
import requests
import urllib.parse
import unittest

def get_pkce_challenge(client_id, client_secret, redirect_uri, user_id,
                    scope=None, nonce=None, state=None):
    headers = {
        'Authorization': 'Bearer {}'
        .format(base64.b64encode(
            json.dumps({'client_id': client_id, 'client_secret': client_secret, 
                      'redirect_uri': redirect_uri, 'state': state}
            ).encode('utf8')).decode('utf8')).decode('hex')
    }
    if user_id:
        headers['User-Agent'] = 'TestClient/0.1'
    if nonce:
        headers['Nonce'] = nonce
    if scope:
        headers['Scope'] = scope
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    headers['Accept'] = 'application/x-www-form-urlencoded'
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    return headers

class TestPKCE(unittest.TestCase):

    def test_valid_challenge(self):
        # Happy-path
        client_id = 'client1'
        client_secret = 'secret1'
        redirect_uri = 'http://example.com/redirect'
        user_id = 'user1'
        challenge = requests.post(
            'http://example.com/authorize', 
            get_pkce_challenge(client_id, client_secret, redirect_uri, user_id)
        ).content
        self.assertEqual(challenge, b'challenge')

    def test_invalid_scope(self):
        # Failure-path
        client_id = 'client1'
        client_secret = 'secret1'
        redirect_uri = 'http://example.com/redirect'
        user_id = 'user1'
        scope = 'invalid:scope'
        headers = get_pkce_challenge(client_id, client_secret, redirect_uri, user_id, scope)
        response = requests.post(
            'http://example.com/authorize', 
            headers, 
            headers['Content-Type']
        )
        assert response.status_code == 400

    def test_private_use_redirect_uri(self):
        # Failure-path
        client_id = 'client1'
        client_secret = 'secret1'
        redirect_uri = 'http://example.com/redirect'
        user_id = 'user1'
        redirect_uri = 'http://example.com/private/redirect'
        headers = get_pkce_challenge(client_id, client_secret, redirect_uri, user_id)
        response = requests.post(
            'http://example.com/authorize', 
            headers, 
            headers['Content-Type']
        )
        assert response.status_code == 400

if __name__ == '__main__':
    unittest.main()
