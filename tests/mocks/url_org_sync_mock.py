from __future__ import division, print_function

from unittest import TestCase, TestLoader
from unittest.mock import patch, Mock
from unittest import TestCase

from bastion import url_org_sync
from bastion import utils

def mock_url_factory():
    return Mock()

def mock_request_factory():
    return {
        'url': mock_url_factory(),
        'method': 'get'
    }

def mock_response_factory(status_code=200, content=b'Hello'):
    return {
        'status_code': status_code,
        'headers': {'content-type': 'application/json'},
        'content': content
    }

class URLTestCase(TestCase):
    def test_sync(self):
        with patch('bastion.url_org_sync.get') as mock_get:
            mock_response = mock_response_factory()
            mock_get.return_value = mock_response
            self.assertEqual(url_org_sync.get('https://example.com').result, mock_response.content)

    def test_sync_status_code(self):
        with patch('bastion.url_org_sync.get') as mock_get:
            mock_response = mock_response_factory(status_code=404)
            mock_get.return_value = mock_response
            self.assertEqual(url_org_sync.get('https://example.com').status_code, 404)

class SyncFunctionTestCase(TestCase):
    def test_sync(self):
        with patch('bastion.url_org_sync.sync') as mock_sync:
            mock_response = mock_response_factory()
            mock_sync.return_value = mock_response
            self.assertEqual(url_org_sync.sync('https://example.com').status_code, 200)

class SyncFunctionWithTimeoutTestCase(TestCase):
    def test_sync(self):
        with patch('bastion.url_org_sync.sync') as mock_sync:
            mock_response = mock_response_factory()
            mock_sync.return_value = mock_response
            self.assertEqual(url_org_sync.sync_with_timeout('https://example.com', 1.0).status_code, 200)
