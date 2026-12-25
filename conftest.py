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
