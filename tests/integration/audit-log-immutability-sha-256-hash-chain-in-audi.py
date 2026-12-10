#!/usr/bin/env python
import os
import hashlib
from services.audit import AuditLog

def test_audit_log_immutable(tmpdir):
    # Create a temporary directory
    temp_dir = str(tmpdir)

    # Create a sample log
    sample_log = {
        'key': 'value'
    }
    audit_log = AuditLog(temp_dir, sample_log)

    # Set the integrity hash
    audit_log.integrity_hash = '1234567890abcdef'

    # Test the immutability check
    assert audit_log.verify_audit_integrity() == True

    # Modify the log
    sample_log['key'] = 'other value'

    # Test the immutability check fails
    assert audit_log.verify_audit_integrity() == False

def test_audit_log_immutable_failure(tmpdir):
    # Create a temporary directory
    temp_dir = str(tmpdir)

    # Create a sample log
    sample_log = {
        'key': 'value'
    }
    audit_log = AuditLog(temp_dir, sample_log)

    # Set the integrity hash
    audit_log.integrity_hash = '1234567890abcdefg'  # incorrect hash

    # Test the immutability check fails
    assert audit_log.verify_audit_integrity() == False
