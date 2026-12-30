"""CORS defaults: empty, so no dev or desktop origin is trusted unless configured."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "app"))

from config import Settings


def _cors_default():
    return Settings.model_fields["cors_origins"].default


def test_default_is_empty():
    assert _cors_default() == []


def test_no_localhost_or_tauri_by_default():
    joined = " ".join(_cors_default())
    assert "localhost" not in joined
    assert "127.0.0.1" not in joined
