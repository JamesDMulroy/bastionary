from lambda_secrets import (
    SecretEntry,
    constant_time_compare,
    create_registry,
    enabled_count,
    fingerprint,
    get_secret,
    list_keys,
    put_secret,
    redact,
    remove_secret,
    rotate_secret,
    set_enabled,
    total_count,
)


def test_create_registry_empty():
    reg = create_registry()
    assert reg.entries == {}
    assert total_count(reg) == 0

def test_put_and_get_secret():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0))
    assert get_secret(reg, 'k1', 0) == 'v1'

def test_remove_secret():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0))
    remove_secret(reg, 'k1')
    assert get_secret(reg, 'k1', 0) is None

def test_disabled_entry():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0, enabled=False))
    assert get_secret(reg, 'k1', 0) is None

def test_rotate_secret():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0))
    assert rotate_secret(reg, 'k1', 'v2', 0) is True
    assert get_secret(reg, 'k1', 0) == 'v2'

def test_rotate_secret_missing():
    reg = create_registry()
    assert rotate_secret(reg, 'nope', 'v2', 0) is False

def test_set_enabled():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0, enabled=False))
    assert set_enabled(reg, 'k1', True) is True
    assert get_secret(reg, 'k1', 0) == 'v1'

def test_total_count():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0))
    put_secret(reg, SecretEntry('k2', 'v2', 's2', 0, 0, 0))
    assert total_count(reg) == 2

def test_enabled_count():
    reg = create_registry()
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0, enabled=True))
    put_secret(reg, SecretEntry('k2', 'v2', 's2', 0, 0, 0, enabled=False))
    assert enabled_count(reg) == 1

def test_list_keys():
    reg = create_registry()
    put_secret(reg, SecretEntry('k2', 'v2', 's2', 0, 0, 0))
    put_secret(reg, SecretEntry('k1', 'v1', 's1', 0, 0, 0))
    assert list_keys(reg) == ['k1', 'k2']

def test_fingerprint():
    fp = fingerprint('hello')
    assert len(fp) == 16
    assert fingerprint('hello') == fingerprint('hello')

def test_redact():
    assert redact('abcdef', 4) == 'abcd**'
    assert redact('abc', 4) == '***'
    assert redact('abc', 0) == '***'

def test_constant_time_compare():
    assert constant_time_compare('abc', 'abc') is True
    assert constant_time_compare('abc', 'xyz') is False
