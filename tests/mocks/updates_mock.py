import numpy as np

def mock_bastionary_update_data():
    np.random.seed(0)
    update_data = {
        'id': 1,
        'user_id': 1,
        'data': np.random.rand(10),
        'timestamp': 0,
        'update_type': 'type1'
    }
    return update_data

def mock_bastionary_update_factory():
    return {
        'get_update': lambda: mock_bastionary_update_data()
    }
