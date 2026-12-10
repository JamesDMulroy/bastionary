from unittest import TestCase
from app import app  # type: ignore
from fastapi import FastAPI
import pytest
import json
from fastapi import Response
import requests

class TestThreatHuntView(TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.response = None

    def test_threat_hunt_view_ok(self):
        client = self.app.test_client()

        client.get('/api/threat-hunt/status', 200, headers=({'content-type': 'application/json'}))

    def test_threat_hunt_view_not_found(self):
        client = self.app.test_client()

        response = client.get('/api/threat-hunt/non-existent-status', status_code=404)
