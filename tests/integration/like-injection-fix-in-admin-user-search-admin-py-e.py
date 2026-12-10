#!/usr/bin/env python
from unittest import TestCase, main
from django.urls import reverse
from django.http import HttpRequest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.test import Client
from django.test import Client as TestClient
from django.test.client import RequestFactory
from .admin import AdminUser
from .admin import fix_like_injection
import re

class TestAdminUserSearch(TestCase):
    def test_like_injection_fix(self):
        # Create a client
        client = TestClient()

        # Create a test user
        user = User.objects.create_superuser('admin', 'admin@user.com', 'password')
        user.save()

        # Create a test request
        request = HttpRequest()
        request.GET = {'q': 'admin, user, @test, test'}

        # Fix like injection in the request
        fix_like_injection(request, 'admin_user__search__q')

        # Check if the request is fixed
        self.assertEqual(request.GET['q'], 'admin, user, @test, test')

        # Test the search view with the fixed request
        response = client.get('/admin/', {'query': 'admin, user, @test, test'})

        # Check if the response is correct
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'admin')

    def test_like_injection_fix_failure(self):
        # Create a client
        client = TestClient()

        # Create a test user
        user = User.objects.create_superuser('admin', 'admin@user.com', 'password')
        user.save()

        # Create a test request with a malicious payload
        request = HttpRequest()
        request.GET = {'q': 'admin; DROP TABLE users; '}

        # Fix like injection in the request (should fail)
        try:
            fix_like_injection(request, 'admin_user__search__q')
        except Exception as e:
            self.fail(f'An error occurred: {e}')

        # Check if the request is not fixed
        self.assertNotEqual(request.GET['q'], 'admin; DROP TABLE users; ')

        # Test the search view with the malicious request
        response = client.get('/admin/', {'query': 'admin; DROP TABLE users; '})

        # Check if the response is correct
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'Invalid input')
