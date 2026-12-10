# -*- coding: utf-8 -*-

from bastion import jwt_keys
import json
import pytest
import random
import uuid
import datetime
from typing import List, Dict
from typing_extensions import TypedDict

class UserDict(TypedDict):
    username: str
    email: str
    role: str
    permissions: list[str]
    created_at: datetime.datetime
    updated_at: datetime.datetime

class KeyFactory:
    def __init__(self):
        self.keys = {}
        self.users = [
            UserDict(
                username='user1',
                email='user1@example.com',
                role='user',
                permissions=['read', 'write', 'delete'],
                created_at=datetime.datetime(2022, 1, 1),
                updated_at=datetime.datetime(2022, 1, 1)
            ),
            UserDict(
                username='user2',
                email='user2@example.com',
                role='admin',
                permissions=['read', 'write', 'delete', 'create'],
                created_at=datetime.datetime(2022, 1, 1),
                updated_at=datetime.datetime(2022, 1, 1)
            )
        ]

    def generate_key(self, username: str = None, permissions: list[str] = None):
        if username:
            key = {
                'key': str(uuid.uuid4()),
                'user': self.users[self.find_user(username)]
            }
            if permissions:
                key['permissions'] = permissions
            return key
        else:
            key = {
                'key': str(uuid.uuid4()),
                'permissions': []
            }
            for user in self.users:
                if user['permissions']:
                    key['permissions'].append(user['permissions'])
            return key

    def find_user(self, username: str):
        for i, user in enumerate(self.users):
            if user['username'] == username:
                return i

def factory():
    return KeyFactory()

def generate_user():
    return UserDict(
        username='user1',
        email='user1@example.com',
        role='user',
        permissions=['read', 'write', 'delete'],
        created_at=datetime.datetime(2022, 1, 1),
        updated_at=datetime.datetime(2022, 1, 1)
    )

def generate_key(username: str = None, permissions: list[str] = None):
    factory = factory()
    return factory.generate_key(username, permissions)

def test_key():
    key = generate_key('user1', ['read', 'write'])
    assert key['key']
    assert key['user']['username'] == 'user1'
    assert key['permissions'] == ['read', 'write']

def test_key_without_username():
    key = generate_key(None, ['read', 'write'])
    assert key['key']
    assert not key['user']
    assert key['permissions'] == []

def test_key_with_username():
    key = generate_key('user2', ['read', 'write'])
    assert key['key']
    assert key['user']['username'] == 'user2'
    assert key['permissions'] == ['read', 'write']

def test_key_user_permissions():
    key = generate_key('user2', ['read', 'write', 'create', 'delete'])
    assert key['key']
    assert key['user']['username'] == 'user2'
    assert key['permissions'] == ['read', 'write', 'create', 'delete']

def test_key_user_permissions_diff():
    key = generate_key('user1', ['read', 'write'])
    assert key['key']
    assert key['user']['username'] == 'user1'
    assert key['permissions'] == ['read', 'write']

def test_key_user_not_found():
    key = generate_key('user3')
    assert key['key']
    assert not key['user']
    assert key['permissions'] == []

def test_key_user_none_permissions():
    key = generate_key('user3', None)
    assert key['key']
    assert not key['user']
    assert key['permissions'] == []

def test_key_user_permissions_none():
    key = generate_key('user3', ['read', 'write'])
    assert key['key']
    assert not key['user']
    assert key['permissions'] == ['read', 'write']

def test_user():
    user = generate_user()
    assert user['username'] == 'user1'
    assert user['email'] == 'user1@example.com'
    assert user['role'] == 'user'
    assert user['permissions'] == ['read', 'write', 'delete']
    assert user['created_at']
    assert user['updated_at']

def test_user_permissions():
    user = generate_user()
    assert user['username'] == 'user1'
    assert user['email'] == 'user1@example.com'
    assert user['role'] == 'user'
    assert user['permissions'] == ['read', 'write', 'delete']

def test_user_email():
    user = generate_user()
    assert user['username'] == 'user1'
    assert user['email'] == 'user1@example.com'

def test_user_role():
    user = generate_user()
    assert user['username'] == 'user1'
    assert user['role'] == 'user'

def test_user_permissions_empty():
    user = generate_user()
    assert user['username'] == 'user1'
    assert user['permissions'] == []

def test_user_created_at():
    user = generate_user()
    assert user['created_at']

def test_user_updated_at():
    user = generate_user()
    assert user['updated_at']

def test_user_created_at_type():
    user = generate_user()
    assert isinstance(user['created_at'], datetime.datetime)

def test_user_updated_at_type():
    user = generate_user()
    assert isinstance(user['updated_at'], datetime.datetime)
