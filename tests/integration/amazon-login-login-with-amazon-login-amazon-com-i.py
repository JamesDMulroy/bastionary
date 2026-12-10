import pytest
import requests
from app import services

class TestAmazonLogin:
    def test_amazon_login_happy_path(self):
        response = services.login.amazon.com.login("username","password")
        assert response.status_code == 200

    def test_amazon_login_empty_credentials(self):
        response = services.login.amazon.com.login("", "")
        assert response.status_code == 401
