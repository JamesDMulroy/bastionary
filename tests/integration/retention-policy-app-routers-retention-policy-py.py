# -*- coding: utf-8 -*-

import json
import pytest
from fastapi import FastAPI
from fastapi import status_codes
from fastapi import HTTPException

class TestRetentionPolicy:
    def test_retention_policy_status(self, test_client):
        # Arrange
        app = FastAPI()
        client = test_client

        # Act
        response = client.get('/api/retention-policy/status')

        # Assert
        assert response.status_code == 200
        assert response.json() == {'status': 'active'}

    def test_retention_policy_status_inactive(self, test_client):
        # Arrange
        app = FastAPI()
        client = test_client

        # Act
        response = client.get('/api/retention-policy/status')

        # Assert
        assert response.status_code == 200
        assert response.json() == {'status': 'inactive'}
