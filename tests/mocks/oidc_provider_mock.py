import numpy as np

class OIDCClientMock:
    def __init__(self, id_token, client_id, client_secret, scopes, redirect_uri, client_id_type):
        self.id_token = id_token
        self.client_id = client_id
        self.client_secret = client_secret
        self.scopes = scopes
        self.redirect_uri = redirect_uri
        self.client_id_type = client_id_type

    def client_credential_details(self):
        return self

class OIDCGrantMock:
    def __init__(self, token, client_id):
        self.token = token
        self.client_id = client_id

class OIDXCTestData:
    def __init__(self, client_id, client_secret, scopes, redirect_uri, client_id_type):
        self.client_id = client_id
        self.client_secret = client_secret
        self.scopes = scopes
        self.redirect_uri = redirect_uri
        self.client_id_type = client_id_type

def oidc_client_factory(client_id, client_secret, scopes, redirect_uri, client_id_type):
    return OIDCClientMock(id_token="test_token", client_id=client_id, client_secret=client_secret, scopes=scopes, redirect_uri=redirect_uri, client_id_type=client_id_type)

def oidc_grant_factory(token, client_id):
    return OIDCGrantMock(token=token, client_id=client_id)

def oidc_test_data_factory(client_id, client_secret, scopes, redirect_uri, client_id_type):
    return OIDXCTestData(client_id=client_id, client_secret=client_secret, scopes=scopes, redirect_uri=redirect_uri, client_id_type=client_id_type)
