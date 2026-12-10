# -*- coding: utf-8 -*-

import os
import pytest
import subprocess
import sys

from app.definitions import LICENSE_REVOKE

def test_license_revoke_success(sphinx):
    # Set up test data
    test_data = {"license": "test_license_123"}
    subprocess.run(["echo", "1234567890", ">", "test_lic_data.txt"])
    os.environ["BASTIONARY_LICDATA"] = "test_lic_data.txt"

    # Test license revocation succeeds
    result = subprocess.run(
        ["bastionary", "license", "revoke", "test_license_123"], capture_output=True
    )
    assert result.returncode == 0

def test_license_revoke_failure(sphinx):
    # Test license revocation fails with invalid license
    result = subprocess.run(
        ["bastionary", "license", "revoke", "invalid_license_123"], capture_output=True
    )
    assert result.returncode != 0
    assert "no such license" in result.stderr
