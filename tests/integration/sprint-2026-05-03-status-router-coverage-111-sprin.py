# test_status_router.py
import json
import unittest

class TestStatusRouter:
    def test_happy_path(self):
        # Test that we get status info for all services when no errors
        resp = requests.get('/status/router')
        assert resp.status_code == 200

    def test_failure_path(self):
        # Test that we get an error when trying to query a non-existent service
        resp = requests.get('/status/router/non-existent-service')
        assert resp.status_code == 404
