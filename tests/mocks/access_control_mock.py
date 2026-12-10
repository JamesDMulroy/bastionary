from typing import Generator

class FakeBastionary:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)

def generate_user_fixture():
    return FakeBastionary(
        id="fake_user",
        username="john",
        email="john@example.com",
        password="123456"
    )

def generate_access_fixture():
    return {
        "id": 1,
        "user_id": generate_user_fixture().id,
        "permissions": ["read", "write", "execute"]
    }

def generate_request_fixture():
    return {
        "user_id": generate_user_fixture().id,
        "access_id": generate_access_fixture().id
    }

def generate_response_fixture(status_code=200):
    return {
        "status_code": status_code,
        "data": generate_access_fixture()
    }
