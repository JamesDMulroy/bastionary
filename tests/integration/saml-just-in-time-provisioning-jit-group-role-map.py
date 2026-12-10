# -*- coding: utf-8 -*-
"""
Tests for SAML Just-In-Time provisioning
"""

import json
import pytest
from app.services.saml_auth import SAMLProvisioning

class TestSAMLProvisioning:
    def test_saml_jit_provision_success(self):
        # Arrange
        saml_user = {
            'saml:username': 'test_user',
            'saml:email': 'test.user@example.com',
            'saml:role': 'admin'
        }
        # Act
        response = SAMLProvisioning().jit_provision(saml_user)
        # Assert
        assert response['username'] == 'test_user'
        assert response['email'] == 'test.user@example.com'
        assert response['role'] == 'admin'

    def test_saml_jit_provision_failure(self):
        # Arrange
        saml_user = {
            'saml:username': 'test_user',
            'saml:email': 'test.user@example.com',
            'saml:role': 'non-existent_role'
        }
        # Act
        response = SAMLProvisioning().jit_provision(saml_user)
        # Assert
        assert response is None
