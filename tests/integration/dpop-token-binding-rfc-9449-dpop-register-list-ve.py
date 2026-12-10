# -*- coding: utf8
import json
import pytest
import webauthn
from webauthn_service import WebAuthnService
from webauthn_service import get_service
from webauthn_service import get_key_type
from webauthn_service import get_webauthn_service
from webauthn_service import make_keypair
from webauthn_service import make_token
from webauthn_service import Service

def test_dpop_registration():
    service = get_service('http://127.0.0.1:5000')
    service.register_user({'username': 'admin'})
    assert service.user_registered('admin')
    assert service.users == [b'admin']

def test_dpop_revoke():
    service = get_service('http://127.0.0.1:5000')
    service.register_user({'username': 'admin'})
    assert service.user_registered('admin')
    assert service.revoke_user('admin')
    assert not service.user_registered('admin')
