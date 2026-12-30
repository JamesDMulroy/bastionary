"""Public sign-up is off on a server unless the owner turns it on."""

from config import Settings


def test_registration_off_without_debug(monkeypatch):
    monkeypatch.delenv("BASTION_ENABLE_PUBLIC_REGISTRATION", raising=False)
    assert Settings(debug=False, _env_file=None).enable_public_registration is False


def test_registration_on_in_debug(monkeypatch):
    monkeypatch.delenv("BASTION_ENABLE_PUBLIC_REGISTRATION", raising=False)
    assert Settings(debug=True, _env_file=None).enable_public_registration is True


def test_registration_explicit_wins(monkeypatch):
    monkeypatch.setenv("BASTION_ENABLE_PUBLIC_REGISTRATION", "true")
    assert Settings(debug=False, _env_file=None).enable_public_registration is True
    monkeypatch.setenv("BASTION_ENABLE_PUBLIC_REGISTRATION", "false")
    assert Settings(debug=True, _env_file=None).enable_public_registration is False
