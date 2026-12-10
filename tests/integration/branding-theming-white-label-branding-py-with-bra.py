# -*- python -*-
import pytest
import os
import json

from app.services.branding import BrandingConfig, BrandingError
from app.branding import branding_config

def test_branding_config():
    # Test happy path:.petstore branding config
    config_path = os.path.join('tests', 'data', 'branding-config.json')
    branding_config_file = os.path.join('tests', 'data', 'branding-config.json')
    assert branding_config.get_config(branding_config_file) == BrandingConfig(
        logo='petstore_logo.png',
        colors={'primary': '#008000', 'secondary': '#000000'},
        css='css/petstore.css',
        favicon='petstore_favicon.ico'
    )

def test_branding_config_failure():
    # Test failure path: no branding config file exists
    with pytest.raises(BrandingError):
        branding_config.get_config('non-existent-config.json')
    with pytest.raises(BrandingError):
        branding_config.get_config('')
