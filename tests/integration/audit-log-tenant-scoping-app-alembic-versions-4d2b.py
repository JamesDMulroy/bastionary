#!/usr/bin/env python

# -*- coding: utf-8 -*-

# tests/integration/alembic/test_add_compliance_and_experiments.py

import pytest

from sqlalchemy import engine, types

from alembic import Base

@pytest.mark.parametrize(
    "config, tenant, user, expected",
    [
        ('dev', None, 'devuser', 'tenant1'),
        ('test', 'tenant1', 'testuser', 'tenant1'),
        ('test', 'tenant2', 'testuser', 'tenant2'),
        ('dev', 'tenant1', 'testuser', 'tenant1'),
    ],
)
def test_audit_log_tenant_scoping(config, tenant, user, expected):
    # Create a test database
    engine = engine.from_config(config)
    connection = engine.connect()

    # Set up the audit log table
    Base.metadata.drop_all(connection, [Base.AuditLogTable])
    Base.metadata.create_all(connection, [Base.AuditLogTable])

    # Perform the audit log operation
    session = Base.Session(connection)
    session.add(Base.AuditLog(
        user,
        Base.AuditLogAction.CREATE_TABLE,
        tenant,
    ))
    session.commit()

    # Query the audit log
    results = session.query(Base.AuditLog).statement.execute(session).fetchall()

    # Assert the results
    assert results == [Base.AuditLog(
        user,
        Base.AuditLogAction.CREATE_TABLE,
        tenant,
    )]

    # Clean up
    session.delete(Base.AuditLog)
    session.commit()
    session.expire_all()

    # Test that the audit log is not accessible to a user without permission
    session = Base.Session(connection)
    results = session.query(Base.AuditLog).statement.execute(session).fetchall()
    assert results == []

def test_audit_log_tenant_scoping_failure():
    # Create a test database
    engine = engine.from_config('test')
    connection = engine.connect()

    # Set up the audit log table
    Base.metadata.drop_all(connection, [Base.AuditLogTable])
    Base.metadata.create_all(connection, [Base.AuditLogTable])

    # Perform the audit log operation with invalid tenant
    session = Base.Session(connection)
    session.add(Base.AuditLog(
        'nonexistentuser',
        Base.AuditLogAction.CREATE_TABLE,
        'tenant1',
    ))
    session.commit()

    # Query the audit log
    results = session.query(Base.AuditLog).statement.execute(session).fetchall()

    # Assert the results
    assert results == []
