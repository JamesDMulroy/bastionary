# -*- coding: utf-8 -*-
import pytest
from sdk.react import BastionaryProvider, BastionarySignIn
from services.branding import get_branding_info
from services.managed_login import get_managed_login_page

def test_bastionary_provider_integration():
    provider = BastionaryProvider()
    assert provider is not None

def test_bastionary_signin_error_integration():
    with pytest.raises(Exception):
        BastionaryProvider().render('non-existent-page')
