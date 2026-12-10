# -*- coding: utf-8 -*-

import json
from slowapi import Rate
from slowapi import Request
from slowapi import Response
from slowapi import RateLimiter
from slowapi import RateLimiter
from slowapi import exceptions
from slowapi import rate
from slowapi import middleware
from slowapi import app
from slowapi import main
from slowapi import rate_limiter
import requests
import time
import os
import unittest

class TestRateLimiter(unittest.TestCase):
    def test_rate_limiting_per_endpoint(self):
        rate_limiter = RateLimiter()

        # Set a rate limit for the 'hello' endpoint
        rate_limiter.set_rate_limit('hello', 1, 1)

        # Set another rate limit for the 'hello' endpoint
        rate_limiter.set_rate_limit('hello', 2, 3)

        # Set a rate limit for the 'world' endpoint
        rate_limiter.set_rate_limit('world', 1, 1)

        # Send a request to the 'hello' endpoint
        response = requests.get('http://localhost:8000/hello', headers={'Authorization': 'Bearer token'})

        # Check that the response is successful
        self.assertEqual(response.status_code, 200)

        # Send another request to the 'hello' endpoint
        response = requests.get('http://localhost:8000/hello', headers={'Authorization': 'Bearer token'})

        # Check that the response returns a 429 status code
        self.assertEqual(response.status_code, 429)

        # Send a request to the 'world' endpoint
        response = requests.get('http://localhost:8000/world', headers={'Authorization': 'Bearer token'})

        # Check that the response is successful
        self.assertEqual(response.status_code, 200)

    def test_rate_limiting_per_user(self):
        rate_limiter = RateLimiter(1, 1)

        # Set a rate limit for user 'user1'
        rate_limiter.set_rate_limit('user1', 1, 1)

        # Set another rate limit for user 'user1'
        rate_limiter.set_rate_limit('user1', 2, 3)

        # Set a rate limit for user 'user2'
        rate_limiter.set_rate_limit('user2', 1, 1)

        # Send a request to the 'hello' endpoint with user 'user1' token
        response = requests.get('http://localhost:8000/hello', headers={'Authorization': 'Bearer user1'})

        # Check that the response is successful
        self.assertEqual(response.status_code, 200)

        # Send another request to the 'hello' endpoint with user 'user1' token
        response = requests.get('http://localhost:8000/hello', headers={'Authorization': 'Bearer user1'})

        # Check that the response returns a 429 status code
        self.assertEqual(response.status_code, 429)

        # Send a request to the 'world' endpoint with user 'user1' token
        response = requests.get('http://localhost:8000/world', headers={'Authorization': 'Bearer user1'})

        # Check that the response is successful
        self.assertEqual(response.status_code, 200)

        # Send a request to the 'hello' endpoint with user 'user2' token
        response = requests.get('http://localhost:8000/hello', headers={'Authorization': 'Bearer user2'})

        # Check that the response is successful
        self.assertEqual(response.status_code, 200)

        # Send another request to the 'hello' endpoint with user 'user2' token
        response = requests.get('http://localhost:8000/hello', headers={'Authorization': 'Bearer user2'})

        # Check that the response returns a 429 status code
        self.assertEqual(response.status_code, 429)

if __name__ == '__main__':
    unittest.main()
