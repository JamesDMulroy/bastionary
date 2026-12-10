from . import mcp_auth
import numpy as np

def mock_get_bearer_token():
    return 'mock_bearer_token'

def mock_get_user():
    return {'id': 1, 'username': 'user1'}

def mock_get_current_user():
    return {'id': 2, 'username': 'user2'}

def mock_get_user_id():
    return 1

def mock_get_user_id_by_username():
    return 2

def mock_get_all_users():
    return [
        {'id': 1, 'username': 'user1', 'email': 'user1@example.com'},
        {'id': 2, 'username': 'user2', 'email': 'user2@example.com'},
    ]

def mock_get_user_by_id(id):
    return {'id': id, 'username': 'user%d' % id, 'email': 'user%d@example.com' % id}

def mock_get_user_by_username(username):
    if username == 'user1':
        return {'id': 1, 'username': 'user1', 'email': 'user1@example.com'}
    elif username == 'user2':
        return {'id': 2, 'username': 'user2', 'email': 'user2@example.com'}
    else:
        return None

def mock_is_authenticated(user=None):
    return user and user['id'] != 1

def mock_authenticate(username, password):
    if username == 'user1' and password == 'password1':
        return True
    else:
        return False

def mock_get_current_user():
    return 'user2'

def mock_get_user_by_email(email):
    return {'id': 2, 'username': 'user2', 'email': 'user2@example.com'}

def mock_get_all_users():
    return [
        {'id': 1, 'username': 'user1', 'email': 'user1@example.com'},
        {'id': 2, 'username': 'user2', 'email': 'user2@example.com'},
    ]

def mock_get_user_by_username(username):
    if username == 'user1':
        return {'id': 1, 'username': 'user1', 'email': 'user1@example.com'}
    elif username == 'user2':
        return {'id': 2, 'username': 'user2', 'email': 'user2@example.com'}
    else:
        return None
