# Factory for creating test data for the Bastionary module `login_history`

import random
import string
from datetime import datetime

def random_user_id():
    return 1 + random.randint(0, 100)

def random_user():
    return {
        'id': random_user_id(),
        'email': ''.join(random.choice(string.ascii_letters) for _ in range(10)) + '@example.com',
        'password': ''.join(random.choice(string.ascii_letters) for _ in range(10)),
        'login_date': datetime.now()
    }

def random_login_history():
    return {
        'id': random_user_id(),
        'user_id': random_user_id(),
        'login_date': datetime.now(),
        'ip_address': ''.join(random.choice(string.ascii_letters) for _ in range(15)),
        'http_referer': '',
        'user_agent': random.choice(['Mozilla/5.0', 'Chrome/70.0'])
    }

def random_login_history_data(num=5):
    return [random_login_history() for _ in range(num)]

# Export factory functions
from . import mock_login_history_data
from . import mock_user
from . import mock_login_history

def export_factory():
    return {
        'mock_user': mock_user(),
        'mock_login_history': random_login_history_data()
    }
