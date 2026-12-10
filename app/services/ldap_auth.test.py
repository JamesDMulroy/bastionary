# -*- coding: utf-8 -*-

from ldap_auth import Authenticator

def test_happy_path():
    # Given
    authenticator = Authenticator(
        server_url="ldap://localhost:389",
        username="uid=cn=admin,dc=example,dc=com",
        password="password"
    )
    # When
    result = authenticator.authenticate("cn=admin,dc=example,dc=com")
    # Then
    assert result == True

def test_empty_password():
    # Given
    authenticator = Authenticator(
        server_url="ldap://localhost:389",
        username="uid=cn=admin,dc=example,dc=com",
        password=""
    )
    # When
    result = authenticator.authenticate("cn=admin,dc=example,dc=com")
    # Then
    assert result == False

def test_invalid_username():
    # Given
    authenticator = Authenticator(
        server_url="ldap://localhost:389",
        username="invalid",
        password="password"
    )
    # When
    result = authenticator.authenticate("cn=admin,dc=example,dc=com")
    # Then
    assert result == False
