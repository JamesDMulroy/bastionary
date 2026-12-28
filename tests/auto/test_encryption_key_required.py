"""Production settings refuse to start without BASTION_ENCRYPTION_KEY."""
import pytest

import config


def _prod(**kw):
    base = {
        "debug": False,
        "jwt_secret": "j" * 40,
        "superadmin_password": "a-long-unique-admin-password",
    }
    base.update(kw)
    return config.Settings(**base)


def test_missing_encryption_key_is_fatal():
    with pytest.raises(SystemExit) as exc:
        config._validate_production_settings(_prod(encryption_key=""))
    assert "BASTION_ENCRYPTION_KEY" in str(exc.value)


def test_debug_mode_allows_missing_key():
    config._validate_production_settings(_prod(debug=True, encryption_key=""))
