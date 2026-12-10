"""
# factory.py

import random
import time
import datetime

def get_random_string(length=10):
    "Generate a random string of given length"
    alphabet = 'abcdefghijklmnopqrstuvwxyz'
    return ''.join(random.choice(alphabet) for _ in range(length))

def get_timestamp():
    "Returns a timestamp as integer in milliseconds"
    return int(time.time() * 1000)

def get_datetime():
    "Returns a datetime as string in ISO format"
    return datetime.datetime.fromtimestamp(get_timestamp()).isoformat()

def get_username():
    "Generate a random username"
    return f"user_{get_random_string(10)}"

def get_email():
    "Generate a random email"
    return f"{get_username()}@example.com"

def get_password():
    "Generate a random password"
    return get_random_string(10)

def get_user_data():
    "Get a random user data"
    return {
        "id": get_random_string(10),
        "username": get_username(),
        "email": get_email(),
        "password": get_password(),
        "created_at": get_datetime(),
        "modified_at": get_datetime()
    }

def get_users(num=5):
    "Get a list of random users"
    return [get_user_data() for _ in range(num)]

def get_user_agent_auth():
    "Get a user agent auth object"
    return {
        "username": get_username(),
        "password": get_password()
    }
"""
from datetime import datetime

def get_user_activity():
    "Get a user activity"
    return {
        "username": get_username(),
        "created_at": get_datetime(),
        "updated_at": get_datetime()
    }
