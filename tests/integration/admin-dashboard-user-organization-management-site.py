from unittest import TestCase
import pytest

from fastapi import FastAPI
from fastapi import FastAPI  # noqa: 404
from fastapi import HTTPException
from fastapi import Response
from fastapi import Request
from fastapi import JSON
from fastapi import JSON  # noqa: 404
from fastapi import HTTPException

class TestAdminDashboard(TestCase):
    def test_success_admin_dashboard(self):
        app = FastAPI()
        client = test_client = app.test_client()
        response = client.get('/site/admin.html')
        assert response.status_code == 200
        assert 'Admin Dashboard' in response.get_data().decode('utf-8')
    def test_failure_non_existent_path(self):
        app = FastAPI()
        client = test_client = app.test_client()
        response = client.get('/site/non-existent/path')
        assert response.status_code == 404
        assert 'Not Found' in response.get_data().decode('utf-8')
