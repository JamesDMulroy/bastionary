"""
# Bastionary mock factory for 'ab_testing' module
import unittest
from unittest.mock import patch
import os
import random

class MockBastionaryFactory:
    def create_ab_testing_context(self):
        return {
            'ab_testing': {
                'id': 'mocked_ab_testing_id_001',
                'name': 'mocked_ab_testing_name_001',
                'start_time': 1643723400,  # 2022-02-01 00:06:20
                'end_time': 1643724100,  # 2022-02-01 00:06:40
                'status': 'RUNNING',
                'user_id': 'mocked_user_id_001',
                'user_group_id': 'mocked_user_group_id_001',
                'created_at': 1643723400,  # 2022-02-01 00:06:20
                'updated_at': 1643723400,  # 2022-02-01 00:06:20
                'total_duration': 10,
                'max_duration': 10,
                'avg_duration': 10,
                'max_memory': 123456789,
                'avg_memory': 123456789,
                'num_samples': 100,
                'num_samples_in_cache': 50,
                'num_samples_in_db': 100,
                'num_samples_in_file': 0,
                'num_samples_in_memory': 0,
                'max_memory_usage': 100000,
                'avg_memory_usage': 123456789,
                'max_cpu': 1.0,
                'avg_cpu': 0.5
            }
        }

def create_test_ab_testing_data():
    factory = MockBastionaryFactory()
    return factory.create_ab_testing_context()

def mocked_bastionary():
    with patch('ab_testing.Bastionary.get_ab_testing_by_id'):
        return create_test_ab_testing_data()
"""
