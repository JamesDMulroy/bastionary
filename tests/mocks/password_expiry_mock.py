"""
# Import required libraries
import numpy as np

def mock_password_expiries():
    np.random.seed(0)
    return [
        {"id": "1234", "user": "admin", "expires": 30},
        {"id": "5678", "user": "test_user", "expires": 15},
        {"id": "9012", "user": "test_user", "expires": 45}
    ]

def mock_get_password_exipry_by_id(id):
    import random
    return random.choice(mock_password_expiries())
 """
