# test_managed_login.py
import pytest
import unittest
from app import services
from app import db

class TestManagedLogin:
    def test_managed_login_happy_path(self):
        # Create a test user and login with a magic link
        with services.login_system.login('test_user') as login:
            magic_link = services.magic_link.MagicLink('test_user', 'test_user@example.com')
            login_token = login.get_login_token()
            assert services.webauthn.WebAuthN.login_with_magic_link(
                    login_token, magic_link.get_magic_link())
        
    def test_managed_login_invalid_magic_link(self):
        # Create a test user and try to login with an invalid magic link
        with services.login_system.login('test_user') as login:
            magic_link = services.magic_link.MagicLink('test_user', 'invalid@example.com')
            with pytest.raises(services.webauthn.WebAuthN.InvalidMagicLink):
                services.webauthn.WebAuthN.login_with_magic_link(
                        services.login_system.login('test_user').get_login_token(), 
                        magic_link.get_magic_link())
