"""
from typing: from typing import *
import numpy as np
import unittest
import numpy as np
from unittest.mock import MagicMock

class MockData:
    def __init__(self):
        self.id = 1
        self.name = "test_user"
        self.description = "Test user description"
        self.created_at = 1643723900
        self.updated_at = 1643723900

class MockActivity:
    def __init__(self):
        self.data = MockData()

class OrgActivity:
    def __init__(self, id: int, data: MockData):
        self.id = id
        self.data = data

class MockOrgActivity:
    def __init__(self):
        return OrgActivity(1, MockData())

def create_mock_org_activity():
    return MockOrgActivity()

def create_mock_org_activity_list(count: int):
    return [create_mock_org_activity() for _ in range(count)]
"""
