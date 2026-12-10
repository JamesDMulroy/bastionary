"""
from unittest.mock import patch, MagicMock, call
import logging
import uuid
import unittest
import pytest

class SessionMock:
    def __init__(self):
        self.user = MagicMock()
        self.auth_backend = 'mock'

class UserMock:
    def __init__(self, id, email, username):
        self.id = id
        self.email = email
        self.username = username

class UserSessionMock:
    def __init__(self, session, user):
        self.session = session
        self.user = user

def mock_bastionary_session():
    return SessionMock()

def mock_bastionary_user(id, email, username):
    return UserMock(id, email, username)

def mock_bastionary_users():
    return [UserMock(uuid.uuid4(), 'user@example.com', 'test_user'), UserMock(uuid.uuid4(), 'admin@example.com', 'test_admin')]

def mock_bastionary_user_session(session, user):
    return UserSessionMock(session, user)

def test_bastionary_session():
    session = mock_bastionary_session()
    return session

def test_bastionary_user():
    user = mock_bastionary_user(uuid.uuid4(), 'user@example.com', 'test_user')
    return user

def test_bastionary_user_session():
    session = mock_bastionary_session()
    user = mock_bastionary_user(uuid.uuid4(), 'user@example.com', 'test_user')
    return mock_bastionary_user_session(session, user)

def test_bastionary_users():
    users = mock_bastionary_users()
    return users

def test_bastionary_user_session_factory():
    session = mock_bastionary_session()
    user = mock_bastionary_user(uuid.uuid4(), 'user@example.com', 'test_user')
    return mock_bastionary_user_session(session, user)
"""
