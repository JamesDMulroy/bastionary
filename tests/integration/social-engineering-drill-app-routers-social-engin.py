# -*- coding: utf-8
"""
Tests for social engineering drill API endpoint at /api/social-engineering-drill/status
"""

import pytest
from app.routers.social_auth import social_auth

class TestSocialEngineeringDrillAPI:
    def test_success_response(self, client):
        # Arrange
        client = client.use_base_url('http://testserver:8000')
        headers = {'Authorization': 'Bearer token'}
        # Act
        response = client.get('/api/social-engineering-drill/status', headers=headers)
        # Assert
        assert response.status_code == 200
        assert response.json == {'status': 'success'}

    def test_no_auth_token(self, client):
        # Act
        client = client.use_base_url('http://testserver:8000')
        # Assert
        response = client.get('/api/social-engineering-drill/status')
        assert response.status_code == 401
        assert response.json == {'error': 'Unauthorized'}
