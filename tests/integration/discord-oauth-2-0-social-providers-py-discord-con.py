# tests/integration/social_providers_test.py

import pytest
import discord
from app import definitions as definitions
from app.commands import social_auth as auth
import app.commands.schemas as schemas

def test_discord_oauth_login_success():
    discord_login = auth.DiscordAuth(
        client_id='test_client_id',
        client_secret='test_client_secret',
        redirect_url='http://localhost:8000/callback',
        redirect_uri='http://localhost:8000/callback',
        scope=['identify', 'connections'],
        state='1234567890'
    )

    auth_result = discord_login.login()

    assert auth_result is not None
    assert isinstance(auth_result, dict)
    assert 'access_token' in auth_result
    assert 'refresh_token' in auth_result
    assert 'expires_in' in auth_result

def test_discord_oauth_login_failure():
    discord_login = auth.DiscordAuth(
        client_id='invalid_client_id',
        client_secret='invalid_client_secret',
        redirect_url='http://localhost:8000/callback',
        redirect_uri='http://localhost:8000/callback',
        scope=['identify', 'connections'],
        state='1234567890'
    )

    with pytest.raises(discord.ClientException):
        auth_result = discord_login.login()
