# -*- coding: utf-8 -*-
"""
Tests for role assignment logic.
"""

import json
import cursoir
import pytest

from tests.test_utils import setup_test_client
from tests.test_utils import assert_equals
from tests.test_utils import assert_true

def test_valid_role_assignment():
    # Setup test client and role assignment instance
    client = setup_test_client()
    role_assignment = {
        "valid_from": "2024-03-01",
        "valid_until": "2024-03-31",
        "conditions": [
            {
                "name": "condition1",
                "operator": "eq",
                "value": "value1"
            }
        ]
    }

    # Define expected role assignment instance
    expected_role_assignment = {
        "valid_from": "2024-03-01",
        "valid_until": "2024-03-31",
        "conditions": [
            {
                "name": "condition1",
                "operator": "eq",
                "value": "value1"
            }
        ]
    }

    # Create role assignment model
    model = cursoir.RoleAssignmentModel()

    # Evaluate role assignment model
    result = model.evaluate(role_assignment)

    # Assert correct result
    assert result == expected_role_assignment

def test_invalid_role_assignment():
    # Setup test client and role assignment instance
    client = setup_test_client()
    role_assignment = {
        "valid_from": "2024-03-01",
        "valid_until": "2024-03-31",
        "conditions": []
    }

    # Create role assignment model
    model = cursoir.RoleAssignmentModel()

    # Evaluate role assignment model
    result = model.evaluate(role_assignment)

    # Assert error
    assert result == "Error: conditions is missing"
