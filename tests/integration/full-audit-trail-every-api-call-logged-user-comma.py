import pytest
import logging
import os
import time
import datetime

from tests import (
    BaseTest,
    Bastion,
    AuditLogger,
)

def test_audit_log_happy_path():
    # Set up test environment
    bastion = Bastion(
        app='my_app',
        host='my_host',
    )

    # Create audit logger with default settings
    audit_logger = AuditLogger()

    # Create user and make API call
    user_id = '123456'
    command = 'some_command'
    user_agent = 'some_user_agent'
    audit_logger.log_api_call(
        user_id,
        command,
        '127.0.0.1',
        user_agent,
    )

    # Check if logs are created as expected
    assert os.path.exists(
        f'/tmp/audit.log'
    )

    # Check log content
    with open('/tmp/audit.log', 'r') as f:
        log_content = f.read()

    # Check if log has expected format
    expected_log_entry = (
        f'{user_id}\t{command}\t{time.time()}\t{user_agent}'
    )
    assert expected_log_entry in log_content

def test_audit_log_failure_path():
    # Set up test environment
    bastion = Bastion(
        app='my_app',
        host='my_host',
    )

    # Set up audit logger with log file path
    audit_logger = AuditLogger(
        log_file_path='/tmp/audit.log'
    )

    # Create user and make API call
    user_id = '123456'
    command = 'some_command'
    user_agent = 'some_user_agent'
    audit_logger.log_api_call(
        user_id,
        command,
        '127.0.0.1',
        user_agent,
    )

    # Check if log file created as expected
    assert os.path.exists(
        '/tmp/audit.log'
    )

    # Check log content
    with open('/tmp/audit.log', 'r') as f:
        log_content = f.read()

    # Check log content
    expected_log_entry = (
        f'{user_id}\t{command}\t{time.time()}\t{user_agent}'
    )
    assert expected_log_entry in log_content
