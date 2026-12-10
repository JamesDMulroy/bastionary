#!/usr/bin/env # -*- coding: utf-8 -*-
"""Tests for Consent versioning."""

import pytest
from unittest import mock
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncContextManager
from alembic import op
from app import db, consent_service, ConsentVersion

@pytest.mark.integration_test
def test_consents_versioning():
    """Test that consent versioning works as expected."""
    engine = create_engine('sqlite://')
    with AsyncContextManager(engine) as session:
        # Create a ConsentVersion with version 1 and create a user
        consent_service = ConsentService(session)
        version1 = consent_service.create_consent_version('1', 'description1')
        user1 = consent_service.create_user('user1')
        # Set the user to version 1
        consent_service.set_consented_version('user1', version1.id)
        # Create another version with same description but different version number
        version2 = consent_service.create_consent_version('2', 'description1')
        # Get the consented version and assert it's version 1
        assert consent_service.get_consented_version('user1') == version1
        # Try setting version 2 to a user that does not exist
        # Should fail because version 2 is not consented by user1
        with pytest.raises(ValueError):
            consent_service.set_consented_version('user2', version2)

@pytest.mark.integration_test
def test_consents_versioning_failure():
    """Test that consent versioning fails when setting a non-existent version."""
    engine = create_engine('sqlite://')
    with AsyncContextManager(engine) as session:
        version1 = ConsentVersion(description='description1')
        version2 = ConsentVersion(description='description2')
        # Set a non-existent version to a user
        with pytest.raises(ValueError):
            consent_service.set_consented_version('user1', version2.id)
