import os
import sys

_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
_APP_DIR = os.path.join(_REPO_ROOT, "app")

# covers: BAS-001 BAS-028
# Match the deployed main:app entrypoint first. Retained app imports remain
# available explicitly; they must not shadow the production modules under test.
sys.path[:] = [_REPO_ROOT, _APP_DIR] + [
    _p for _p in sys.path if _p not in (_REPO_ROOT, _APP_DIR)
]

# Keep config.get_settings() from raising SystemExit when run from a different directory
# than the one the app is installed in
os.environ.setdefault("BASTION_DEBUG", "true")
