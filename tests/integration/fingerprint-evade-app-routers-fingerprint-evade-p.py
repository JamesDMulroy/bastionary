# -*- coding: utf-8 -*-

import os
import pytest
from unittest import TestCase, mock
import requests
from flask import current_app

class TestFingerprintEvadeStatusAPI(unittest):
    def test_status(self):
        url = "/api/fingerprint-evade/status"
        response = requests.get(url)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_status_unauth(self):
        url = "/api/fingerprint-evade/status"
        response = requests.get(url)
        assert response.status_code == 401

# Run all tests
def main():
    suite = unittest.defaultTestSuite()
    runner = unittest.TextTestRunner()
    runner.run(suite)

if __name__ == "__main__":
    main()
