import pytest

from app import services, routers, config

def test_auth_login_success(spotify_oauth):
    app_config = config.get_config()
    auth_data = spotify_oauth.login(
        client_id=app_config['SPOTIFY_CLIENT_ID'],
        client_secret=app_config['SPOTIFY_CLIENT_SECRET']
    )
    assert auth_data['access_token'] is not None
    assert auth_data['token_type'] is not None

def test_auth_login_failure(spotify_oauth):
    app_config = config.get_config()
    auth_data = spotify_oauth.login(
        client_id='Invalid_client_id',
        client_secret='Invalid_client_secret'
    )
    assert auth_data is None
