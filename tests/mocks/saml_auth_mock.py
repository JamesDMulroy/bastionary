# -*- coding: utf-8 -*-

"""
This module contains factories for generating realistic test fixtures
for the Bastionary module.
"""

import unittest
import numpy as np
import os

class FakeUser:
    def __init__(self, user_id, password):
        self.user_id = user_id
        self.password = password

def fake_user_factory():
    return FakeUser(12345, "sillypassword")

def fake_users():
    return [
        FakeUser(12345, "sillypassword"),
        FakeUser(54321, "notsosecure"),
        FakeUser(67890, "ilovepython")
    ]

class FakeSession:
    def __init__(self, user_id):
        self.user_id = user_id
        self.session_id = 54321
        self.auth_data = {"token": "somefakeauthdata"}

def fake_session_factory(user_id):
    return FakeSession(user_id)

def fake_session_factory_invalid(user_id):
    return FakeSession(user_id + 1)

def fake_session_factories():
    return [FakeSession(12345), FakeSession(54321), FakeSession(67890)]

def fake_sessions():
    return [
        FakeSession(12345),
        FakeSession(54321),
        FakeSession(67890)
    ]

def fake_auth_data():
    return {"token": "somefakeauthdata"}

def fake_auth_datas():
    return [
        {"token": "somefakeauthdata"},
        {"token": "notsosecuredata"},
        {"token": "ilovepythondata"}
    ]

def fake_user_ids():
    return [12345, 54321, 67890]

def fake_user_id():
    return 54321

def fake_user_ids():
    return np.random.randint(1, 10000)
