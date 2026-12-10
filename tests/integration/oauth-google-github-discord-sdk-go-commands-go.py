# -*- coding: utf-8 -*-
import logging
import pytest
import unittest
import requests
import oauth
from oauth import google, github, discord

class TestOAuth(unittest.TestCase):
    def test_google(self):
        scope = 'https://www.googleapis.com/auth/userinfo.profile'
        token = oauth.GoogleToken(
            client_id='your_client_id',
            client_secret='your_client_secret',
            scope=scope,
            redirect_uri='your_redirect_uri'
        ).get_authorize_url()
        response = requests.post(
            'https://accounts.google.com/o8/' + scope,
            headers={'Content-Type': 'application/x-www-url-form-urlencoded'},
            data={'code': '1234567890'}
        )
        assert response.status_code == 200

    def test_github_failure(self):
        scope = 'read:public_key'
        with pytest.raises(Exception):
            oauth.GithubToken(
                client_id='your_client_id',
                client_secret='your_client_secret',
                scope=scope,
                redirect_uri='your_redirect_uri'
            ).get_access_token('1234567890')

if __name__ == '__main__':
    unittest.main()
