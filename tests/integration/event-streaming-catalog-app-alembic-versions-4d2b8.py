# -*- coding: utf-8 -*-
"""
Unit tests for Event streaming catalog.
"""

import pytest

from alembic import db
from alembic import models

# Set up the database for testing
def setup_test_db():
    db.set_connection()

# Create test data
def create_test_data():
    user = models.User(name='TestUser', email='test@example.com')
    user.create()
    return user

# Test happy path
def test_event_streaming_catalog_happy_path():
    setup_test_db()
    user = create_test_data()
    assert user.id == 1
    assert user.name == 'TestUser'
    assert user.email == 'test@example.com'
    # Test event streaming
    events = user.stream_events()
    assert len(events) == 1
    assert events[0].id == 1
    assert events[0].data == 'Test event'

# Test failure path: test case with invalid user data
def test_event_streaming_catalog_failure_path():
    setup_test_db()
    user = models.User(name='', email='')
    with pytest.raises(db.IntegrityError):
        user.create()
        events = user.stream_events()
        assert len(events) == 1
        assert events[0].id == 1
        assert events[0].data == 'Test event'
