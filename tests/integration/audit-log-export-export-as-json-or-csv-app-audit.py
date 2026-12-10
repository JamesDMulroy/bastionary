# -*- coding: utf-8 -*-

import pytest
import app
import json
import numpy as np
from unittest.mock import patch
from unittest.mock import MagicMock
from app import audit

def test_audit_log_export_success():
    # Arrange
    data = {"id": 1, "type": "user", "timestamp": "2022-01-01 12:00:00"}
    mock_log = MagicMock()
    mock_log.write.return_value = None
    with patch("app.audit.open", return_value=mock_log):
        # Act
        result = audit.export_as_json(data)
        # Assert
        assert result == json.loads('{"id": 1, "type": "user", "timestamp": "2022-01-01 12:00:00"}')

def test_audit_log_export_csv_failure():
    # Arrange
    data = {"id": 1, "type": "user", "timestamp": "2022-01-01 12:00:00"}
    with pytest.raises(Exception):
        audit.export_as_csv(data)
