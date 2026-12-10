# -*- coding: utf-8 -*-
"""
Mock factory for 'step_up_auth' module.

Export factory functions producing realistic test fixtures.
"""

import random
import datetime
import time

class User:
    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.password = password

    def __str__(self):
        return f"{self.username} - {self.email}"

class AuthRequest:
    def __init__(self, user, timestamp):
        self.user = user
        self.timestamp = timestamp

class AuthResponse:
    def __init__(self, user, token, expires_at):
        self.user = user
        self.token = token
        self.expires_at = expires_at

def create_random_user():
    username = f"user_{random.getrandbits(8)}"
    email = f"user_{random.getrandbits(8)}@example.com"
    password = "password123"
    return User(username, email, password)

def create_random_request(user):
    timestamp = int(time.time())
    return AuthRequest(user, timestamp)

def create_random_response(user, token):
    expires_at = int(time.time() + 100000)
    return AuthResponse(user, token, expires_at)

factory = {
    "user": create_random_user,
    "request": create_random_request,
    "response": create_random_response
}

def create_fixture(**kwargs):
    return {
        "user": factory["user"](kwargs["user"]),
        "request": factory["request"](kwargs["user"]),
        "response": factory["response"](kwargs["user"], kwargs["token"])
    }
