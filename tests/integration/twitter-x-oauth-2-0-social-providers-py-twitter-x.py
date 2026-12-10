import pytest

from app.services.social_auth import (
    TwitterX,
    get_user_info
)

def test_twitter_x_oauth_happy_case():
    with TwitterX(
        client_id="1234567890", 
        client_secret="abcdefghijklmnopqrstuvwxyz",
        access_token="token123"
    ) as twitter_x:
        user_info = get_user_info(twitter_x)
        assert user_info["user_id"] == 12345

def test_twitter_x_oauth_fail_case():
    with TwitterX(
        client_id="1234567890", 
        client_secret="notasecret"
    ) as twitter_x:
        assert twitter_x is None
