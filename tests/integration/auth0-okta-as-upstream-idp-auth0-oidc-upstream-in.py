from __future__ import print_function

import json
import pytest
import requests
import unittest

from flask import Flask
from flask_bastion import Auth0, SocialAuth

class TestAuth0OktaIntegrationTest:
    def test_auth0_okta_happy_path(self):
        with requests.session() as client:
            app = Flask('test_app')
            app.config['TESTING'] = True
            app.config['TESTING_SESSION'] = client

            from app.services.social_auth import SocialAuth

            auth0 = Auth0(
                client_id='client_id',
                client_secret='client_secret',
                domain='https://auth0.com',
                token_issuer='https://auth0.com/issuer'
            )

            social_auth = SocialAuth(auth0)

            response = client.get('/auth0/okta/authorize', headers={'Accept': 'application/json'})
            response_data = response.json
            assert response.status_code == 200

    def test_auth0_okta_failure_path(self):
        with requests.session() as client:
            app = Flask('test_app')
            app.config['TESTING'] = True
            app.config['TESTING_SESSION'] = client

            from app.services.social_auth import SocialAuth

            auth0 = Auth0(
                client_id='client_id',
                client_secret='client_secret',
                domain='https://auth0.com',
                token_issuer='https://auth0.com/issuer'
            )
            auth0.token_api = None  # disable the token API endpoint

            social_auth = SocialAuth(auth0)

            response = client.get('/auth0/okta/authorize')
            response_data = response.json
            assert response.status_code == 400  # Auth0/Okta failed to provide a response
