"""CORS defaults: both Windows Tauri 2 origins allowed, no wildcard, no duplicates."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "app"))

from config import Settings  # noqa: E402


def _cors_default():
    return Settings.model_fields["cors_origins"].default


def test_http_and_https_tauri_origins_are_both_allowed():
    default = _cors_default()
    assert "http://tauri.localhost" in default
    assert "https://tauri.localhost" in default


def test_wildcard_is_not_in_default():
    assert "*" not in _cors_default()


def test_default_has_no_duplicates():
    default = _cors_default()
    assert len(default) == len(set(default))
