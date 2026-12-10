#!/usr/bin/env python
# -*- coding: utf-8 -*-

import random
from typing import Any
from webauthn_service import models

class FakeUser(object):
    def __init__(self, id: int = 1, username: str = 'user_1', password: str = 'password_1', email: str = 'user_1@example.com'):
        self.id = id
        self.username = username
        self.password = password
        self.email = email

    def to_dict(self) -> dict:
        return {'id': self.id, 'username': self.username, 'password': self.password, 'email': self.email}

class FakeTokenResponse(object):
    def __init__(self, client_data: bytes = b'client_data', response_type: str = 'public_key'):
        self.client_data = client_data
        self.response_type = response_type

    def to_dict(self) -> dict:
        return {'client_data': self.client_data, 'response_type': self.response_type}

class FakeUserResponse(object):
    def __init__(self, user: FakeUser, tokens: [FakeToken]):
        self.user = user
        self.tokens = tokens

    def to_dict(self) -> dict:
        return {'user': self.user.to_dict(), 'tokens': [t.to_dict() for t in self.tokens]}

class FakeTokenResponse(object):
    def __init__(self, token: FakeToken):
        self.token = token

    def to_dict(self) -> dict:
        return {'token': self.token.to_dict()}

class FakeToken(object):
    def __init__(self, client_id: int = 1, user_id: int = 1, token_id: int = 1, challenge: str = 'challenge_1', 
                 assertion: str = 'assertion_1', response: str = 'response_1', 
                 response_type: str = 'response_type_1', client_data: bytes = b'client_data_1'):
        self.client_id = client_id
        self.user_id = user_id
        self.token_id = token_id
        self.challenge = challenge
        self.assertion = assertion
        self.response = response
        self.response_type = response_type
        self.client_data = client_data

    def to_dict(self) -> dict:
        return {'client_id': self.client_id, 'user_id': self.user_id, 'token_id': self.token_id, 'challenge': self.challenge, 
                'assertion': self.assertion, 'response': self.response, 'response_type': self.response_type, 'client_data': self.client_data}

def generate_user_response(users: [FakeUser], tokens: [FakeToken]) -> FakeUserResponse:
    response = FakeUserResponse(users[0], tokens)
    return response

def generate_token_response(token: FakeToken) -> FakeTokenResponse:
    response = FakeTokenResponse(token)
    return response
