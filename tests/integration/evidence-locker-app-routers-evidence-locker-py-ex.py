import pytest

# -*- coding: utf-8 -*-

from flask import jsonify

from app import create_app, db
from tests.utils import get_mocked_app
from tests.mock_data import mock_evidence_locker_status, mock_evidence_locker_status_error

# Fixture fixture
@pytest.fixture
def app():
    return get_mocked_app()

# Test cases
def test_get_evidence_locker_status_happy_path(app):
    # Arrange
    app.app_name = 'evidence_locker'
    client = app.test_client()

    # Act
    response = client.get('/api/evidence-locker/status')

    # Assert
    assert response.json == mock_evidence_locker_status

def test_get_evidence_locker_status_failure_path(app):
    # Arrange
    app.app_name = 'evidence_locker'
    client = app.test_client()

    # Act
    response = client.get('/api/evidence-locker/status')

    # Assert
    assert response.status_code == 500
