# -*- coding: utf-8 -*-

import requests
from tests.integration.conftest import BaseIntegrationTest

class TestKeyEscrow(BaseIntegrationTest):
    def test_key_escrow_status_get_happy_path(self):
        # Act
        response = self._get('/api/key-escrow/status')

        # Assert
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['status'], 'active')

    def test_key_escrow_status_get_error_path(self):
        # Act
        response = self._get('/api/key-escrow/status')

        # Assert
        self.assertEqual(response.status_code, 404)
