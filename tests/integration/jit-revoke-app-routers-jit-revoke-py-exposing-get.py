import pytest
import json
import unittest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi import Response
from fastapi import Request
from fastapi import HTTPException
from fastapi import status
from fastapi import JSON
from fastapi import headers
from fastapi import responses
from fastapi import APIRoute
from fastapi import API
from fastapi import HTTPException
from fastapi import responses
from fastapi import status
from fastapi import JSON
from fastapi import Request
from fastapi import FastAPI
from unittest import TestCase
from unittest import TestLoader
from unittest import TestRunner

class TestJitRevokeIntegrationTest(unittest.TestCase):

    def test_jit_revoke(self):
        app = FastAPI()
        client = TestClient()
        response = client.get('/api/jit-revoke/status')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['status'], 'success')

    def test_jit_revoke_unauthed_user(self):
        app = FastAPI()
        client = TestClient()
        client2 = TestClient()
        client2.set_header('Authorization', 'Bearer invalid_token')
        response = client2.get('/api/jit-revoke/status')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json['error'], 'unauthorized')
