import pytest
import ast
import json

from app.services.compliance import ComplianceService
from app.services.compliance.delegated_admin import DelegatedAdminService

def test_delegated_admin_happy_path():
    # Set up test environment
    app = create_test_app()
    compliance_service = ComplianceService(app)
    delegated_admin_service = DelegatedAdminService(app)

    # Create a test user
    user = {
        'username': 'testuser',
        'org_id': 1,
        'team_ids': [1],
        'scopes': ['delegate:admin'],
        'permissions': ['read']
    }

    # Create delegated admin for test user
    delegated_admin = delegated_admin_service.create_delegated_admin(user)

    # Get delegated admin's scope and permissions
    scope = delegated_admin_service.get_scope(delegated_admin.id)
    assert scope == 'testuser:1:delegate:admin'

    # Check if user has delegated admin privileges
    assert compliance_service.has_delegated_admin_privileges(user)

    # Revoke delegated admin
    delegated_admin_service.revoke_delegated_admin(delegated_admin.id)

    # Check if user no longer has delegated admin privileges
    assert not compliance_service.has_delegated_admin_privileges(user)

def test_delegated_admin_scope_check():
    # Set up test environment
    app = create_test_app()
    compliance_service = ComplianceService(app)
    delegated_admin_service = DelegatedAdminService(app)

    # Create a test user with different scope
    user = {
        'username': 'testuser',
        'org_id': 2,
        'team_ids': [2],
        'scopes': ['delegate:admin:scope:2'],
        'permissions': ['read']
    }

    # Create delegated admin for test user with different scope
    delegated_admin = delegated_admin_service.create_delegated_admin(user)

    # Get delegated admin's scope and permissions
    scope = delegated_admin_service.get_scope(delegated_admin.id)
    assert scope == 'testuser:2:delegate:admin:scope:2'

    # Check if user has delegated admin privileges for correct scope
    assert compliance_service.has_delegated_admin_privileges(user, scope)
    # Check if user does not have delegated admin privileges for incorrect scope
    assert not compliance_service.has_delegated_admin_privileges(user, 'testuser:1:delegate:admin')

def create_test_app():
    # Create a mock Flask app
    from flask import Flask
    app = Flask(__name__)

    # Set up mock database
    from app.models import db
    db.create_all()

    # Set up services
    from app.services.compliance import ComplianceService
    from app.services.compliance.delegated_admin import DelegatedAdminService

    # Set up logger
    from app.loggers import logger

    return app

def create_test_user():
    # Create a mock user object
    from app.models import User

    user = User(
        username='testuser',
        org_id=1,
        team_ids=[1],
        scopes=['delegate:admin:scope:1'],
        permissions=['read']
    )

    return user
