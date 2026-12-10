# -*- coding: utf-8 -*-

"""
Tests for the Forensic Export view.
"""

import pytest
import numpy as np
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase, client
from rest_framework.authtestsuite.api import APITestCase

from app.routers.forensic_export import ForensicExportView

class TestForensicExport(APITestCase):
    def test_forensic_export_get(self):
        url = reverse('forensic-export:status')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Forensic export status')

    def test_forensic_export_get_unauthenticated(self):
        # Test that unauthenticated access returns a 401
        url = reverse('forensic-export:status')
        response = self.client.get(url, HTTP_USER_AGENT=None)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
