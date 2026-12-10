"""
import json
import pytest
from aiohttp import web
from aiohttp.server import static
from unittest import mock
from aiohttp.test import use_mock
import unittest
from unittest.mock import patch
from test import test_app
from test import test_app_csrf_guard

class TestCsrfGuard(unittest.IsolatedAsyncioTestCase):
    async def test_csrf_guard_success(self):
        # Setup
        app = test_app_app()
        test_app.set_csrf_guard_app(app)
        client = web.TestClient(app)
        resp = await client.get('/api/csrf-guard/status')
        # Assert
        assert resp.status == 200
        assert json.loads(resp.text) == {'csrf_status': 'active'}

    async def test_csrf_guard_no_csrf_cookie(self):
        # Setup
        app = test_app_app()
        test_app.set_csrf_guard_app(app)
        client = web.TestClient(app)
        # Make sure to send a request without any session cookie
        resp = await client.get('/api/csrf-guard/status')
        # Assert
        assert resp.status == 200
        assert json.loads(resp.text) == {'csrf_status': 'inactive'}

if __name__ == '__main__':
    unittest.main()
"""
