# test_admin_audit_log.py
import pytest
import numpy as np
import ast

def test_admin_audit_log_success():
    import bastion
    import bastion.admin_audit_log
    from test_fixtures import fixture

    # Setup test fixture
    fixture.initialize('test_admin_audit_log_success')

    # Get a sample admin audit log
    admin_audit_log = fixture.get_admin_audit_log()

    # Create a filter that filters only admin audit logs with level='INFO'
    filter = {'level': 'INFO'}

    # Get filtered admin audit logs
    filtered_admin_audit_logs = bastion.admin_audit_log.filter(admin_audit_log, filter)

    # Check if the filtered admin audit logs are correct
    assert len(filtered_admin_audit_logs) == 1
    assert filtered_admin_audit_logs[0].levelname == 'INFO'
    assert filtered_admin_audit_logs[0].levelcode == 'i'

def test_admin_audit_log_failure():
    import pytest
    import bastion
    import bastion.admin_audit_log
    from test_fixtures import fixture

    # Setup test fixture
    fixture.initialize('test_admin_audit_log_failure')

    # Get a sample admin audit log
    admin_audit_log = fixture.get_admin_audit_log()

    # Create a filter that filters only admin audit logs with level='ERROR'
    filter = {'level': 'WARNING'}

    # Try to get filtered admin audit logs
    with pytest.raises(bastion.admin_audit_log.AuditLogFilteringError):
        filtered_admin_audit_logs = bastion.admin_audit_log.filter(admin_audit_log, filter)
