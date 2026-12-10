# -*- coding: utf-8 -*-
import base64
import hmac
import hashlib
import time
import unittest
from unittest import TestCase
import numpy as np
import requests
from app.middleware.hmac_signing import HmacSigningMiddleware

class TestHmacSigningMiddleware(TestCase):
    def test_hmac_signing(self):
        key='mysecret'
        path = '/'
        timestamp=int(time.time())
        nonce = 'abc123'

        signing = HmacSigningMiddleware(key, 1, 100, 0.2)

        headers={'X-Bastion-Signature': signing.create_header(path, timestamp, nonce, 'GET / HTTP/1.1').decode('utf-8')}
        response = signing.request('http://example.com', 'GET / HTTP/1.1', headers=headers, data='hello world', params={})
        self.assertEqual(response.status_code, 200)
        self.assertIn('X-Bastion-Signature', response.headers)
        self.assertEqual(response.headers['X-Bastion-Signature'], headers['X-Bastion-Signature'])

        # failure: duplicate nonce
        nonce = 'abc123'  # duplicate
        with self.assertRaises(ValueError):
            headers={'X-Bastion-Signature': signing.create_header(path, timestamp, nonce, 'GET / HTTP/1.1').decode('utf-8')}
            signing.request('http://example.com', 'GET / HTTP/1.1', headers=headers, data='hello world', params={})
