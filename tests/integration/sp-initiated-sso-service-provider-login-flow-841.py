import pytest

import sdk
from tests.unit_tests import integration_test

class TestSPSSOIntegration:
    @pytest.mark.integration
    def test_sp_sso_happy_path(self):
        client = sdk.BastionClient()
        user = sdk.User()
        user.id = '12345'
        user.name = 'testuser'
        provider = sdk.Provider()
        provider.id = '12345'
        provider.name = 'testprovider'
        response = client.service_provider_login(user, provider)
        assert response.status_code == 200

    @pytest.mark.integration
    def test_sp_sso_failure_path(self):
        client = sdk.BastionClient()
        user = sdk.User()
        user.id = '99999'
        provider = sdk.Provider()
        provider.id = '99999'
        with pytest.raises(sdk.BastionError):
            client.service_provider_login(user, provider)
