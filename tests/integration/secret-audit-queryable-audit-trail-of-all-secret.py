# -*- coding: utf-8 -*-

import pytest
import os
import sys
import logging
import json
import base64
from unittest import mock
from app import services
from app import models

def test_audit_log_success():
    # Arrange
    # Given
    app_name = 'test_audit_log'
    mock_db = mock.Mock()
    mock_db.write.return_value = True

    # Act
    services.AuditService(app_name, 'read', '/secret/1', '123')

    # Assert
    assert mock_db.write.call_count == 2

def test_audit_log_failure():
    # Arrange
    # Given
    app_name = 'test_audit_log'
    mock_db = mock.Mock()
    mock_db.write.return_value = False

    # Act
    with pytest.raises(SystemError):
        services.AuditService(app_name, 'read', '/secret/1', '123')

    # Assert
    assert mock_db.write.call_count == 0
