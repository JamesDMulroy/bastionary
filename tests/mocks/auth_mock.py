"""
import numpy as np
import pandas as pd
import torch

class FakeUser:
    def __init__(self, user_id: int, username: str, password: str):
        self.user_id = user_id
        self.username = username
        self.password = password

class FakeSession:
    def __init__(self, user: FakeUser):
        self.user = user

class FakeResponse:
    def __init__(self, status_code: int):
        self.status_code = status_code
        self.headers = {}
        self.content = ""

def fake_user_factory(user_id: int, username: str, password: str):
    return FakeUser(user_id, username, password)

def fake_session_factory(user: FakeUser):
    return FakeSession(user)

def fake_response_factory(status_code: int):
    return FakeResponse(status_code)
"""
