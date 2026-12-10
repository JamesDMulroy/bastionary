from __future__ import absolute_import, division, print_function, unicode_literals

import datetime
import json
import logging
import os
import unittest
import uuid

from unittest.mock import patch, MagicMock

import bastion

class UserFactory:
    def __init__(self):
        self.users = {}

    def create_user(self, username=None, email=None, password=None):
        user = {
            "id": uuid.uuid4(),
            "username": username or "user_" + str(uuid.uuid4()),
            "email": email or f"user_{uuid.uuid4()}@example.com",
            "password": password or "password123",
            "created_at": datetime.datetime.now(),
            "updated_at": datetime.datetime.now(),
            "is_active": True,
            "is_admin": False
        }
        self.users[user["username"]] = user
        return user

class AuthHooksFactory:
    def __init__(self):
        self.users = {}

    def create_user(self, username=None, email=None, password=None):
        return UserFactory().create_user(username, email, password)

    def create_request(self, username=None, method="GET", path="/test", data=None):
        return {
            "method": method,
            "path": path,
            "headers": {},
            "body": {},
            "query_string": {},
            "username": username or self.create_user("user_{}".format(uuid.uuid4()))
        }

    def create_bearer_token(self, username=None, token=None):
        return {
            "username": username or self.create_user("user_{}".format(uuid.uuid4()))["username"],
            "token": token or self.create_user("user_{}".format(uuid.uuid4()))["id"]
        }

def create_bearer_token(username=None, token=None):
    return AuthHooksFactory().create_bearer_token(username, token)

def create_request(username=None, method="GET", path="/test", data=None):
    return AuthHooksFactory().create_request(username, method, path, data)

def create_user(username=None, email=None, password=None):
    return AuthHooksFactory().create_user(username, email, password)

def test_user():
    return AuthHooksFactory().create_user("user_{}".format(uuid.uuid4()))

def test_request():
    return AuthHooksFactory().create_request("user_{}".format(uuid.uuid4()))
