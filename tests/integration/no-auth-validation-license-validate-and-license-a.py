import pytest

from sdk.python.bastionary.client import Client, get_config

class TestLicenseValidation:
    def test_license_valid(self):
        client = Client(get_config())
        result = client.LICENSE.VALIDATE('license_token')
        assert result == 200

    def test_license_invalid(self):
        client = Client(get_config())
        result = client.LICENSE.ACTIVATE('license_token')
        assert result == 401
