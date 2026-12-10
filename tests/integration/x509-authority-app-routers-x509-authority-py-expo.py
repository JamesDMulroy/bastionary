# -*- coding: utf-8 -*-

"""
Tests for x509_authority module
"""

from __future__ import print_function

import pytest
import os
import requests

from app.routers.x509_authority import API

class TestX509Authority:
    def test_x509_authority_status(self):
        # Arrange
        url = '/api/x509-authority/status'
        expected_status_code = 200

        # Act
        response = requests.get(url)

        # Assert
        assert response.status_code == expected_status_code

    def test_x509_authority_status_not_found(self):
        # Arrange
        url = '/api/x509-authority/non-existent-status'

        # Act
        response = requests.get(url)

        # Assert
        assert response.status_code == 404
