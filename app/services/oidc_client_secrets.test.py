from __future__ import print_function

from .oidc_client_secrets import OIDCClientSecrets

def test_happy():
    secrets = OIDCClientSecrets({'scopes': ['scope1', 'scope2']})
    secrets.add_client_secret('client1', 1, '12345')
    secrets.add_client_secret('client2', 2, '23456')
    assert len(secrets.get_client_secrets('client1')) == 1
    assert len(secrets.get_client_secrets('client2')) == 1
    assert len(secrets.get_client_secrets('client3')) == 0

def test_no_scpes():
    secrets = OIDCClientSecrets({'scopes': []})
    assert len(secrets.get_client_secrets('client1')) == 0

def test_no_client():
    secrets = OIDCClientSecrets({'scopes': ['scope1', 'scope2']})
    assert len(secrets.get_client_secrets('client1')) == 0

def test_get_client_secret():
    secrets = OIDCClientSecrets({'scopes': ['scope1', 'scope2']})
    secret = secrets.get_client_secret('client1', 'scope1')
    assert secret.client_id == 'client1'
    assert secret.client_secret == 1
    assert secret.scope == 'scope1'

def test_get_client_secret_missing():
    secrets = OIDCClientSecrets({'scopes': ['scope1', 'scope2']})
    try:
        secrets.get_client_secret('client1', 'non_scope')
    except KeyError:
        pass

def test_get_client_secret_unknown():
    secrets = OIDCClientSecrets({'scopes': ['scope1', 'scope2']})
    try:
        secrets.get_client_secret('non_client', 'scope1')
    except ValueError:
        pass
