"""Private signing keys are written owner-only, race-safe, with no copies kept."""
import os
import stat
import sys

import pytest

from services import jwt_keys

POSIX = not sys.platform.startswith("win")


@pytest.fixture
def key_path(tmp_path, monkeypatch):
    path = tmp_path / "jwt_private.pem"
    monkeypatch.setattr(jwt_keys, "_PRIVATE_KEY_PATH", path)
    jwt_keys.get_rsa_keys.cache_clear()
    yield path
    jwt_keys.get_rsa_keys.cache_clear()


def test_new_key_is_created_owner_only(key_path):
    private_pem, public_pem = jwt_keys.get_rsa_keys()
    assert key_path.read_bytes() == private_pem
    assert b"PUBLIC KEY" in public_pem
    if POSIX:
        assert stat.S_IMODE(os.stat(key_path).st_mode) == 0o600


def test_losing_worker_uses_the_winners_key(key_path):
    winner, _ = jwt_keys._generate_rsa_keypair()
    loser, _ = jwt_keys._generate_rsa_keypair()
    key_path.write_bytes(winner)
    assert jwt_keys._create_key_file(key_path, loser) == winner
    assert key_path.read_bytes() == winner


def test_rotation_replaces_key_and_keeps_no_copy(key_path, monkeypatch):
    monkeypatch.setattr(jwt_keys, "get_settings",
                        lambda: type("S", (), {"jwt_algorithm": "RS256"})())
    old, _ = jwt_keys.get_rsa_keys()
    result = jwt_keys.rotate_signing_key(reason="test")
    assert key_path.read_bytes() != old
    assert "archive_path" not in result
    assert [p.name for p in key_path.parent.iterdir()] == [key_path.name]
    if POSIX:
        assert stat.S_IMODE(os.stat(key_path).st_mode) == 0o600
    assert jwt_keys.get_rsa_keys()[0] == key_path.read_bytes()
