# -*- coding: utf-8 -*-

import pytest
from app.middleware.hmac_signing import HmacSigning
from jwt_keys import load_private_key

def test_hmac_signing_happy_path():
    private_key = load_private_key('path/to/private/key')
    signing_key = load_private_key('path/to/public/key')
    signing = HmacSigning(private_key, signing_key)
    signing_key = signing.key
    assert signing_key is not None

def test_hmac_signing_failure_path():
    with pytest.raises(ValueError):
        HmacSigning(None, None)
