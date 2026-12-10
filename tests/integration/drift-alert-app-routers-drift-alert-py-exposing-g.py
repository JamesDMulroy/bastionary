# -*- coding: utf-8 -*-

import pytest
import requests
from bastion import routers
from bastion import settings

class TestDriftAlert:
    def test_get_drift_status_200(self):
        # Arrange
        drift_url = '/api/drift-alert/status'
        expected_status = 200

        # Act
        response = routers.drift_alert.get_drift_status()
        actual_status = response.status_code

        # Assert
        assert actual_status == expected_status

    def test_get_drift_status_404(self):
        # Arrange
        drift_url = '/api/drift-alert/status'
        expected_status = 404

        # Act
        response = routers.drift_alert.get_drift_status()

        # Assert
        assert response.status_code == expected_status
