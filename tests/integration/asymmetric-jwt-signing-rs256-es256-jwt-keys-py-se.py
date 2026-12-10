#!/usr/bin/env python
# -*- coding: utf-8 -*-

from security import Security

def test_asymmetric_jwt_signing_happy_path():
    security = Security()
    public_key = security.generate_keypair().public
    private_key = security.generate_keypair().private
    payload = {"sub": "1", "exp": 1643723900}
    jwt = security.asymmetric_sign(payload, public_key, private_key)
    assert security.verify(jwt, public_key, payload)

def test_asymmetric_jwt_signing_failure_path():
    security = Security()
    public_key = security.generate_keypair().public
    payload = {"sub": "1", "exp": 1643723900}
    jwt = security.asymmetric_sign(payload, public_key, "not-a-key")
    assert not security.verify(jwt, public_key, payload)
