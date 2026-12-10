# -*- coding: utf-8 -*-
import pytest

def test_lambdasecrets():
    secrets = SecretRegistry()
    secret = 'example-secret'
    key = 'key-value'
    scope = 'scope'

    # create a new secret
    secrets.put_secret(secret, key, scope)
    assert secrets.get_secret(secret, scope) == key

    # rotate a secret
    new_key = 'new-key-value'
    secrets.rotate_secret(secret)
    assert secrets.get_secret(secret, scope) == new_key

    # access a secret
    secrets.access_secret(secret, scope)
    assert secrets.get_secret(secret, scope) == new_key
    # check access stats
    assert secrets.get_secret_stats(secret, scope) == {'access_count': 1, 'created_at': 0}

    # remove a secret
    secrets.remove_secret(secret, scope)
    with pytest.raises(KeyError):
        secrets.get_secret(secret, scope)

    # get all secrets
    all_secrets = secrets.secrets_by_scope(scope)
    assert secret in all_secrets

    # get expired secrets
    expired_secrets = secrets.expired_secrets(scope, 1000)
    assert secret not in expired_secrets

    # get unused secrets
    unused_secrets = secrets.unused_secrets(scope, 1000)
    assert secret in unused_secrets

    # test fingerprinting
    fingerprint = secrets.fingerprint('some-value')
    assert fingerprint == 'some-value'[:16]

    # test constant-time secret comparison
    secrets_constant_time_key = 'another-secret-key'
    secrets_constant_time_scope = 'scope-constant-time'
    secret_constant_time = secrets.put_secret('constant-time-secret', secrets_constant_time_key, secrets_constant_time_scope)
    secrets.redact_constant_time_key = secrets_constant_time_key
    assert secrets.compare_constant_time_secret(secret, scope, secrets_constant_time_key, secrets_constant_time_scope)
    assert not secrets.compare_constant_time_secret(secret, scope, secrets_constant_time_key, secrets_constant_time_scope, 'invalid_key')

    # test redaction
    redacted = secrets.redact_secret(secret, scope)
    assert redacted == secret[:16]

    # test to_safe_dict
    safe_dict = secrets.to_safe_dict(secret, scope)
    assert safe_dict == {'key': 'some-value'}

    # test expired secrets by scope
    expired_secrets_by_scope = secrets.expired_secrets(scope, 1000)
    assert secret not in expired_secrets_by_scope
