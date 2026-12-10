# -*- coding: utf-8 -*-
"""
Integration tests for `app/alembic/versions/4d2b8f7e9c10_add_compliance_and_experiments.py`
"""

import pytest
from datetime import datetime
from sqlalchemy import exc
import unittest
from tests.unit_tests.base import (
    IntegrationTestBase,
    get_bastionary_instance
)

class TestServiceHealth(IntegrationTestBase):
    def test_service_health(self):
        bastionary = get_bastionary_instance()
        with pytest.raises(exc.DataError):
            bastionary.service_health('all')

    def test_service_not_found(self):
        bastionary = get_bastionary_instance()
        with pytest.raises(exc.DataError, message='Service not found'):
            bastionary.service_health('UnknownService')
