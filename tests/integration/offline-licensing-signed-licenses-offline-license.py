from typing import Dict

import os
import pytest
import subprocess
import numpy as np
import scipy
import app

class OfflineLicenseTest:
    def test_offline_license_happy_path(self):
        # Create an empty directory for the test data
        test_dir = "/tmp/test_offline_license"
        if os.path.exists(test_dir):
            os.rmtree(test_dir)
        os.mkdir(test_dir)

        # Generate a key pair for testing
        keyfile = f"{test_dir}/keypair.key"
        command = f"openssl genrsa {keyfile}"
        subprocess.run(command, shell=True)

        # Create a sample license file
        license_file = f"{test_dir}/license.txt"
        with open(license_file, "w") as f:
            f.write("Sample license content")

        # Create a signed license file
        signed_license_file = f"{test_dir}/signed_license.txt"
        app.services.offline_license.sign_license(license_file, keyfile, signed_license_file)

        # Verify the signed license file
        verify_result = app.services.offline_license.verify_license(signed_license_file, keyfile)
        assert verify_result == 0

        # Cleanup
        os.remove(license_file)
        os.remove(signed_license_file)

    def test_offline_license_failure_path(self):
        # Create an empty directory for the test data
        test_dir = "/tmp/test_offline_license"
        if os.path.exists(test_dir):
            os.rmtree(test_dir)
        os.mkdir(test_dir)

        # Create a non-existent license file
        license_file = f"{test_dir}/license.txt"
        with open(license_file, "w") as f:
            f.write("Sample license content")

        # Call the offline license service with a non-existent license file
        signed_license_file = f"{test_dir}/signed_license.txt"
        try:
            app.services.offline_license.sign_license(license_file, "keyfile", signed_license_file)
        except Exception as e:
            assert isinstance(e, app.exceptions.LicenseError)
            assert e.status_code == 1

        # Cleanup
        os.remove(license_file)
