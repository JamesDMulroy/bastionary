from tauri import Tauri
import pytest

def test_mfa_pending_token():
    t = Tauri('test_mfa_token')
    t.set_mfa_code('abc123')
    token = t.get_pending_token('https://example.com/callback_url', 10)
    assert token is not None
    assert len(token) > 0

def test_mfa_pending_token_invalid_code():
    t = Tauri('test_mfa_token')
    token = t.get_pending_token('https://example.com/callback_url', 10)
    assert token is None
