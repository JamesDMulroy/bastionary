import pytest
import numpy as np

class BrandingConfig:
    def __init__(self, id, logo, colors, css, favicon):
        self.id = id
        self.logo = logo
        self.colors = colors
        self.css = css
        self.favicon = favicon

def test_branding_success():
    branding_config = BrandingConfig('org1', 'logo.png', ['#000', '#000'], '<style>...</style>', 'favicon.ico')
    assert branding_config.id == 'org1'
    assert branding_config.logo == 'logo.png'
    assert branding_config.colors == ['#000', '#000']

def test_branding_bad_input():
    branding_config = BrandingConfig('org1', 'logo.png', ['#000', '#000'], '<style>...</style>', 'favicon.ico')
    with pytest.raises(Exception):
        BrandingConfig('org2', None, ['#000', '#000'], '<style>...</style>', 'favicon.ico')
