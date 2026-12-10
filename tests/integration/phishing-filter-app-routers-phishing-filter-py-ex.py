# -*- coding: utf-8; -*-
import pytest
import numpy as np
from app.routers.phishing_filter import PhishingFilter

class PhishingFilterTest:
    def test_get_phishing_filter_status(self):
        # Happy-path test
        app = PhishingFilter()
        response = app.get('http://example.com')
        assert response.status == 200
        assert response.headers['Content-Type'] == 'text/html'
        assert response.body == 'OK'

    def test_get_phishing_filter_status_unhealthy(self):
        # Failure-path test
        app = PhishingFilter()
        response = app.get('http://example.com/invalid-url')
        assert response.status == 404
        assert response.headers['Content-Type'] == 'text/plain'
        assert response.body == 'Not Found'
