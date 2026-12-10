from __future__ import print_function

import os
import random
import re
import string
import sys
import unittest

from mock import mock

# Define a mock WebhookService class
class WebhookService:
    def __init__(self, name, url):
        self.name = name
        self.url = url
        self.payload = {}
        self.headers = {}

    def get_name(self):
        return self.name

    def get_url(self):
        return self.url

    def get_payload(self):
        return self.payload

    def get_headers(self):
        return self.headers

# Define a function to return a fixture
def webhook_service_factory():
    # Return a mock WebhookService object
    return WebhookService("my-webhook-service", "https://example.com/webhook")

# Define another fixture to return an error response
def error_response():
    return "HTTP Error 500: Internal Server Error"

# Define a fixture to return a successful response
def success_response():
    return '{"status": "OK", "data": "example data"}'

# Define a fixture to return an invalid JSON response
def invalid_json_response():
    return '{"error": "Invalid JSON"}'

# Define a fixture to return a mock request
def request_factory():
    return {
        'method': 'GET',
        'url': 'https://example.com/api/v1/endpoint',
        'headers': {
            'Host': 'example.com',
            'Accept': 'application/json'
        },
        'body': 'example body'
    }

# Define a fixture to return a mock response
def response_factory(status_code=200, payload='{}', headers={}, content=''):
    return {
        'status_code': status_code,
        'payload': payload,
        'headers': headers,
        'content': content
    }
