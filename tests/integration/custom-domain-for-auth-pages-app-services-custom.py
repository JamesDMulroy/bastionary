from __future__ import division
from builtins import str
from unittest import mock
import pytest
import app
import app.routers.custom_domain
import app.services.custom_domain

class TestCustomDomainService:
    def test_custom_domain_happy_path(self):
        # GIVEN
        app.services.custom_domain.CUSTOM_DOMAIN_ROOT = 'test-custom-domain'
        app.routers.custom_domain.CUSTOM_DOMAIN_NAME = 'test-custom-domain'
        domain_name = 'test-custom-domain'

        # WHEN
        result = app.services.custom_domain.verify(domain_name)

        # THEN
        assert result is not None

    def test_custom_domain_failure_path(self):
        # GIVEN
        app.services.custom_domain.CUSTOM_DOMAIN_ROOT = ''
        domain_name = 'test-custom-domain'

        # WHEN
        with pytest.raises(app.services.custom_domain.DomainNotFound):
            app.services.custom_domain.verify(domain_name)

        # THEN
        # NO assertion needed for exception
