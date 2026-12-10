"""pytest -s tests/integration/test_4d2b8f7e9c10_add_compliance_and_experiments.py"""

import pytest
import os
import tempfile
from unittest.mock import mock
from tests import utils
from tests import setup

def test_offline_verification(tmpdir):
    # Create a mock LicenseFile instance
    license_file = setup.LicenseFile(
        id='1234567890',
        signature='my_signature',
        expiry='2022-01-01',
        machine_fingerprint='my_fingerprint'
    )

    # Store the license file
    store_path = os.path.join(tmpdir, 'license.json')
    license_file_path = os.path.join(tmpdir, 'license.json')
    license_file_path = setup.store_license(license_file_path, license_file=license_file_path)

    # Mock out the file path for the LicenseFile instance
    license_file = setup.LicenseFile(
        id='1234567890',
        signature='my_signature',
        expiry='2022-01-01',
        machine_fingerprint='my_fingerprint',
        file_path=store_path
    )

    # Run the test with the mock license file
    with tempfile.NamedTemporaryDirectory() as tempdir:
        # Create a mock directory for storing the license file
        store_path = os.path.join(tempdir, 'license.json')

        # Store the license file
        setup.store_license(store_path, license_file=license_file)

        # Verify the license file has been stored correctly
        assert os.path.exists(store_path)
        assert os.path.getsize(store_path) > 0

        # Create a mock license file
        license_file_mock = mock.Mock()
        license_file_mock.id = '1234567890'
        license_file_mock.signature = 'my_signature'
        license_file_mock.expiry = '2022-01-01'
        license_file_mock.machine_fingerprint = 'my_fingerprint'
        license_file_mock.file_path = store_path

        # Create a mock LicenseFile instance
        license_file = setup.LicenseFile(license_file_mock)

        # Run the test
        result = setup.offline_verify(license_file)

        # Check the result
        assert result == setup.Result.SUCCESS

        # Test with a non-existing file
        with pytest.raises(setup.LicenseFileError):
            setup.offline_verify(setup.LicenseFile(license_file=None))

        # Test with invalid signature
        invalid_license_file = setup.LicenseFile(
            id='1234567890',
            signature='invalid_signature',
            expiry='2022-01-01',
            machine_fingerprint='my_fingerprint',
            file_path=store_path
        )
        with pytest.raises(setup.LicenseFileError):
            setup.offline_verify(invalid_license_file)

        # Test with expired license
        expired_license_file = setup.LicenseFile(
            id='1234567890',
            signature='my_signature',
            expiry='2020-01-01',
            machine_fingerprint='my_fingerprint',
            file_path=store_path
        )
        with pytest.raises(setup.LicenseFileError):
            setup.offline_verify(expired_license_file)
