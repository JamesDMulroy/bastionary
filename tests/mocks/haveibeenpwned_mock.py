"""
from datetime import datetime, timedelta
from typing import Dict

def mock_bastionary_user():
    return {
        'id': 1,
        'username': 'john_doe',
        'email': 'john@example.com',
        'phone': '123-456-7890'
    }

def mock_bastionary_password():
    return {
        'password': 'weak_password_123',
        'salt': 'random_salt',
        'iterations': 1,
        'date': datetime.now(),
        'hash': 'mocked_hash',
        'algorithm': 'mocked_algorithm'
    }

def mock_bastionary_user_password_pair():
    return {
        'user': mock_bastionary_user(),
        'password': mock_bastionary_password()
    }

def mock_bastionary_user_list():
    return [
        mock_bastionary_user_password_pair(),
        {
            'user': mock_bastionary_user(),
            'password': mock_bastionary_password()
        },
        {
            'user': mock_bastionary_user(),
            'password': mock_bastionary_password()
        }
    ]

def mock_bastionary_data():
    return {
        'users': mock_bastionary_user_list(),
        'user_passwords': mock_bastionary_user_list(),
        'user_passwords_with_extraneous_info': mock_bastionary_user_list()
    }

def mock_bastionary_user_password_data():
    return {
        'users': mock_bastionary_user(),
        'passwords': {
            'user1': mock_bastionary_password(),
            'user2': mock_bastionary_password()
        }
    }

def mock_bastionary_passwords_data():
    return {
        'passwords': {
            'user1': mock_bastionary_password(),
            'user2': mock_bastionary_password()
        }
    }
"""
