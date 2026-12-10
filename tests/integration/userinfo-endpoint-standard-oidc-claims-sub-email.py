# test_user_info.py
from fastapi import FastAPI
import pytest
import json

app = FastAPI()

class UserInfo:
    def __init__(self, sub: str, email: str, name: str, picture: str):
        self.sub = sub
        self.email = email
        self.name = name
        self.picture = picture

def test_user_info_happy_path():
    user_info = UserInfo("sub", "email", "John Doe", "https://example.com/picture")
    assert user_info.sub == "sub"
    assert user_info.email == "email"
    assert user_info.name == "John Doe"
    assert user_info.picture == "https://example.com/picture"

def test_user_info_missing_required_fields():
    with pytest.raises(Exception):
        user_info = UserInfo("sub", None, "John Doe", "https://example.com/picture")
        assert user_info.sub == "sub"
        assert user_info.email == None
        assert user_info.name == "John Doe"
        assert user_info.picture == "https://example.com/picture"

def test_user_info_invalid_type():
    with pytest.raises(TypeError):
        user_info = UserInfo("sub", 123, "John Doe", "https://example.com/picture")
        assert user_info.sub == "sub"
        assert user_info.email == "email"
        assert user_info.name == "John Doe"
        assert user_info.picture == "https://example.com/picture"
