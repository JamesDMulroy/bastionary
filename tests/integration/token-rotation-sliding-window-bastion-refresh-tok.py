#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from datetime import datetime, timedelta
from app.routers.oidc import OidcToken

@pytest.mark.parametrize(
    "refresh_token, expires_at, expected_expires_at",
    [
        ("token1", datetime.utcnow() + timedelta(days=1), datetime.utcnow() + timedelta(days=1)),
        ("token2", datetime.utcnow() + timedelta(days=2), datetime.utcnow() + timedelta(days=2)),
    ]
)
def test_sliding_window_refresh_token(refresh_token, expires_at, expected_expires_at):
    from app.utils.security import create_refresh_token
    assert create_refresh_token(refresh_token, expires_at) == expected_expires_at

@pytest.mark.parametrize(
    "refresh_token, days, expected_expires_at",
    [
        ("token1", 0, datetime.utcnow() + timedelta(days=0)),
        ("token1", 1, datetime.utcnow() + timedelta(days=1)),
        ("token1", 2, datetime.utcnow() + timedelta(days=2)),
        ("token1", 3, datetime.utcnow() + timedelta(days=3)),
    ]
)
def test_sliding_window_refresh_token_refresh_token(refresh_token, days, expected_expires_at):
    from app.utils.security import create_refresh_token
    from app.routers.oidc import OidcToken
    token = OidcToken(refresh_token, expires_at)
    assert token.refresh_token_sliding_window(days) == expected_expires_at

    # Failure path
@pytest.mark.parametrize(
    "refresh_token, days, expected_expires_at",
    [
        ("token1", 0, datetime.utcnow() + timedelta(days=0)),
        ("token1", -1, datetime.utcnow() - timedelta(days=1)),
    ]
)
def test_sliding_window_refresh_token_refresh_token_failure_path(refresh_token, days, expected_expires_at):
    from app.utils.security import create_refresh_token
    from app.routers.oidc import OidcToken
    with pytest.raises(Exception):
        OidcToken(refresh_token, datetime.utcnow() + timedelta(days=1)).refresh_token_sliding_window(days)
