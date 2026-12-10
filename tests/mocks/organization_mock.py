import numpy as np

def mock_bastion():
    return {
        'id': 1,
        'name': 'test',
        'description': 'This is a test organization',
        'created_at': 1634467200,
        'updated_at': 1634467200,
        'parent': None
    }

def mock_bastion_array():
    return np.array([mock_bastion() for _ in range(5)])

def mock_bastion_list():
    return [mock_bastion() for _ in range(5)]
