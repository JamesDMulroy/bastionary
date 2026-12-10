# -*- coding: utf-8 -*-

import pytest
from astunpy import SAMLApp

def test_saml_attribute_mapping_happy():
    app = SAMLApp()
    app.attribute_mapping = {
        "username": "username",
        "mail": "email"
    }
    assert app.saml_attributes == {
        "username": "username",
        "mail": "email"
    }

def test_saml_attribute_mapping_failure():
    with pytest.raises(Exception):
        app = SAMLApp()
        app.attribute_mapping = {
            "unknown-attr": "value"
        }
        assert app.saml_attributes == {}
