import os
import sys

_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
_APP_DIR = os.path.join(_REPO_ROOT, "app")

# covers: BAS-001 BAS-028
# The app lives in one tree, app/, which is what the image ships (main:app).
# Unqualified imports in the tests must resolve there.
sys.path[:] = [_APP_DIR, _REPO_ROOT] + [
    _p for _p in sys.path if _p not in (_REPO_ROOT, _APP_DIR)
]

# Keep config.get_settings() from raising SystemExit when run from a different directory
# than the one the app is installed in
os.environ.setdefault("BASTION_DEBUG", "true")
# Superadmin MFA (BS1) is on by default in the app. Tests about other features
# use superadmins with no second factor, so the suite turns it off; the env
# var also covers tests that rebuild settings with get_settings.cache_clear().
os.environ.setdefault("BASTION_ADMIN_REQUIRE_MFA", "false")

import pytest


@pytest.fixture(autouse=True)
def _admin_mfa_off_unless_tested(monkeypatch):
    """Keep the cached settings in step with BASTION_ADMIN_REQUIRE_MFA=false;
    tests/auto/test_admin_mfa_required.py turns the gate back on and tests it."""
    from config import get_settings
    monkeypatch.setattr(get_settings(), "admin_require_mfa", False)
