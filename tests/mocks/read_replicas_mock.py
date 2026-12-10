import numpy as np

from . import util

def mock_replica_config():
    return {
        'name': 'mock-replica-config',
        'type': 'test-replica-type',
        'params': {
            'foo': 'bar',
        }
    }

def mock_replica_config_array():
    return np.array([
        {
            'name': 'mock-replica-config-array-1',
            'type': 'test-replica-type-1',
            'params': {
                'foo': 'bar-1',
            }
        },
        {
            'name': 'mock-replica-config-array-2',
            'type': 'test-replica-type-2',
            'params': {
                'foo': 'bar-2',
            }
        },
    ])

def mock_replica_config_dict():
    return {
        'replica-1': {
            'name': 'mock-replica-config-1',
            'type': 'test-replica-type-1',
            'params': {
                'foo': 'bar-1',
            }
        },
        'replica-2': {
            'name': 'mock-replica-config-2',
            'type': 'test-replica-type-2',
            'params': {
                'foo': 'bar-2',
            }
        },
    }

def mock_replica_config_list():
    return [
        {
            'name': 'mock-replica-config-list-1',
            'type': 'test-replica-type-1',
            'params': {
                'foo': 'bar-1',
            }
        },
        {
            'name': 'mock-replica-config-list-2',
            'type': 'test-replica-type-2',
            'params': {
                'foo': 'bar-2',
            }
        },
    ]
