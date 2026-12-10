import pytest
import json
import base64
import time
import requests
import unittest

class LoginTest(unittest.TestCase):
    def test_login(self):
        # Happy-path test: login with valid credentials
        email = 'happy-path-user@example.com'
        password = 'happy-path-pass'
        response = requests.post(
            'http://localhost:5000/api/login',
            headers={'Content-Type': 'application/json'},
            data={
                'email': email,
                'password': password
            }
        )
        self.assertEqual(response.json()['status'], True)
        self.assertEqual(response.json()['data']['username'], 'Happy-path User')
        self.assertEqual(len(response.json()['data']['jwt']), 32) # Check JWT length

    def test_login_invalid_email_password(self):
        # Failure-path test: login with invalid email + password
        email = ''
        password = ''
        response = requests.post(
            'http://localhost:5000/api/login',
            headers={'Content-Type': 'application/json'},
            data={
                'email': email,
                'password': password
            }
        )
        self.assertEqual(response.json()['status'], False)
        self.assertEqual(response.json()['data']['errors'], ['Invalid email', 'Invalid password'])
