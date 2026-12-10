"""
# This module provides mock functions for testing the `guest_auth` module
from unittest import mock

def get_mock_guest_db():
    # Return a mock database
    from datetime import datetime
    from typing import Dict, List
    from uuid import uuid4
    from flask import Flask
    from flask.testing import TestCase

    class Guest:
        def __init__(self, id: int, email: str, name: str):
            self.id = id
            self.email = email
            self.name = name

    guest_db = {
        1: Guest(1, "test@example.com", "Test User"),
        2: Guest(2, "other@example.com", "Other User"),
    }

    def _get_guest_by_id(guest_id):
        # Return a guest from the mock database by id
        return guest_db.get(guest_id)

    return _get_guest_by_id

def get_mock_user():
    # Return a mock user
    from flask import current_app

    class MockUser:
        def __init__(self, id: int, email: str, name: str, password: str):
            self.id = id
            self.email = email
            self.name = name
            self.password = password

    user = MockUser(1, "test@example.com", "Test User", "test_password")

    return user

def get_mock_user_manager():
    # Return a mock user manager
    from flask import current_app

    class MockUserManager:
        def __init__(self, app):
            self.app = app

        def authenticate(self, email: str, password: str):
            # Return True for valid auth; False otherwise
            return True if (email == "test@example.com" and password == "test_password") else False

        def get_users(self):
            # Return a list of mock users
            mock_users = [
                get_mock_user()
            ]

            return mock_users

    manager = MockUserManager(None)

    return manager

def get_mock_flask_app():
    # Return a mock flask app
    from flask import Flask

    app = Flask(__name__)

    return app
"""
