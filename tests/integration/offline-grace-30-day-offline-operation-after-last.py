"""
import os
import datetime
import pytest
from tests.integration.base import BaseIntegrationTest

class OfflineGraceTest(BaseIntegrationTest):
    def test_offline_grace_happy(self):
        self.run_test(
            name="offline_grace_happy",
            schema='{"name": "offline_grace_test", "type": "table", "description": "off-line grace", "columns": ["id", "ts"]}',
            data='{"id": 1, "ts": "2022-01-01 00:00:00"}',
            validation_success_expected=True,
            validation_success_message="Validation passed!",
            offline_grace_duration='1 day',
            offline_grace_start='2022-01-01 00:00:00',
            expected_offline_grace_duration='1 day 0:00:00',
            expected_offline_grace_end='2022-01-02 00:00:00',
            expected_last_validation='2022-01-01 00:00:00',
            expected_last_validation_result=1
        )

    def test_offline_grace_failure(self):
        self.run_test(
            name="offline_grace_failure",
            schema='{"name": "offline_grace_test", "type": "table", "description": "off-line grace", "columns": ["id", "ts"]}',
            data='{"id": 1, "ts": "2022-01-01 00:00:00"}',
            validation_success_expected=False,
            validation_failure_message='Validation failed: Last successful validation not found',
            offline_grace_duration='1 day',
            offline_grace_start='2022-01-01 00:00:00',
            expected_offline_grace_duration=None
        )
"""
