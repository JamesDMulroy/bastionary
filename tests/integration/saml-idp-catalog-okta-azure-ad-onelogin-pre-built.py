"""
Tests for SAML IdP catalog integration
"""

import pytest

from tests.integration_tests.suites.saml_idp_catalog import SAMLIdpCatalogSuite

def test_saml_idp_catalog_happy_path():
    # Arrange
    suite = SAMLIdpCatalogSuite()

    # Act
    suite.run_tests()

def test_saml_idp_catalog_failure_path():
    # Arrange
    suite = SAMLIdpCatalogSuite()

    # Act
    suite.run_tests(error_on_failure=True)
