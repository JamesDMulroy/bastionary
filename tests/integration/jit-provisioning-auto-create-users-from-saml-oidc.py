# -*- coding: utf-8 -*-
import pytest
from app import services
import numpy as np

def test_jit_provisioning_happy_path():
    saml_assertion = {
        'issuer': 'test.issuer.com',
        'assertion': 'test_assertion.xml',
        'subject': 'test.user.com'
    }
    user = services.saml_provision_user(saml_assertion)
    assert user is not None
    assert user.issuer == 'test.issuer.com'
    assert user.username == 'test.user.com'

def test_jit_provisioning_failure_path():
    saml_assertion = {
        'issuer': 'test.issuer.com',
        'assertion': 'non_existent.xml',
        'subject': 'test.user.com'
    }
    with pytest.raises(Exception) as exc_info:
        services.saml_provision_user(saml_assertion)
    assert exc_info.type == services.SAMLException
