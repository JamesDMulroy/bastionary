# -*- coding: utf-8 -*-

import uuid
from __future__ import print_function

class OidcConsentFactory:
    def __init__(self):
        # Oidc client factory settings
        self.client_id = 'client123'
        self.client_secret = 'client456'
        self.redirect_uri = 'http://localhost/oidc/endpoint'
        self.scopes = ['openid', 'profile']

    def create_client(self, name='default_client'):
        return Client(name=name)

class Client:
    def __init__(self, name):
        self.name = name
        self.id = str(uuid.uuid4())
        self.client_id = self.id
        self.client_secret = self.id
        self.redirect_uri = 'http://localhost/oidc/endpoint'
        self.scopes = ['openid', 'profile']

    def create_access_token_request(self):
        return AccessTokenRequest(self.id, self.client_id, self.client_secret, self.redirect_uri, self.scopes)

class AccessTokenRequest:
    def __init__(self, id, client_id, client_secret, redirect_uri, scopes):
        self.id = id
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scopes = scopes
        self.token_type = 'Bearer'
        self.grant_type = 'client_credentials'
        self.client_assertion = str(uuid.uuid4())
        self.client_assertion_not_before = '2022-01-01T00:00:00'
        self.client_assertion_expires = '2022-01-01T01:00:00'

    def create_assertion_response(self):
        return AssertionResponse(self.id, self.client_id, self.client_secret, self.redirect_uri, self.scopes)

class AssertionResponse:
    def __init__(self, id, client_id, client_secret, redirect_uri, scopes):
        self.id = id
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scopes = scopes
        self.access_token = str(uuid.uuid4())
        self.expires_in = 3600

    def create_user_info_response(self):
        return UserInfoResponse(self.id, self.client_id, self.client_secret, self.redirect_uri, self.scopes)

class UserInfoResponse:
    def __init__(self, id, client_id, client_secret, redirect_uri, scopes):
        self.id = id
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scopes = scopes
        self.sub = str(uuid.uuid4())
        self.username = 'test_user'
        self.name = 'Test User'
        self.email = 'test@example.com'
        self.preferred_username = 'test_user'
        self.family_name = 'Doe'
        self.given_name = 'Test'
        self.birth_date = '1990-01-01T00:00:00'
        self.email_verified = 'true'
        self.phone_number = '1234567890'
        self.address = {
            'street_address': '123 Main St',
            'postal_code': '12345',
            'locality': 'San Jose',
            'region': 'CA',
            'country': 'USA'
        }
