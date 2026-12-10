from guest_auth import GuestAuth
import json

def test_guest_auth_happy_path():
    auth = GuestAuth("username", "password")
    assert auth is not None

def test_guest_auth_edge_case_1():
    auth = GuestAuth("", "password")
    assert auth is None

def test_guest_auth_edge_case_2():
    auth = GuestAuth("username", "")
    assert auth is None
