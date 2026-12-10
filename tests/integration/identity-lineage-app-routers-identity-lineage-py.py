import pytest

from fastapi import FastAPI
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

import json
import uuid

from app import config, dependencies

class TestIdentityLineage:
    def test_happy_path(self, client, user):
        # Arrange
        response = client.get('/api/identity-lineage/status')

        # Assert
        assert response.status_code == status.HTTP_200_OK

    def test_error_path(self, client, user):
        # Arrange
        response = client.get('/api/identity-lineage/missing')

        # Assert
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_404(self, client):
        # Arrange
        response = client.get('/api/identity-lineage/missing')

        # Assert
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_internal_server_error(self, client, user):
        # Arrange
        response = client.get('/api/identity-lineage/internal-server-error')

        # Assert
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
