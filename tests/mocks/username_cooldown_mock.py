"""
# Define mock factory for username_cooldown module

from collections import defaultdict
import uuid

class MockFactory:
    def __init__(self, num_users=10):
        self.num_users = num_users
        self.users = self._create_users(num_users)

    def _create_users(self, num_users):
        return [UserFactory().create_user() for _ in range(num_users)]

    def get_users(self):
        return self.users

class UserFactory:
    def __init__(self):
        self.users = []

    def create_user(self):
        user = User()
        self.users.append(user)
        return user

class User:
    def __init__(self):
        self.id = str(uuid.uuid4())
        self.username = f"username_{self.id}"
        self.cooldown_time = 0

def get_user():
    return UserFactory().create_user()

def get_users(num_users):
    return MockFactory(num_users=num_users).get_users()

def get_user_with_cooldown_time(cooldown_time):
    user = get_user()
    user.cooldown_time = cooldown_time
    return user
"""
