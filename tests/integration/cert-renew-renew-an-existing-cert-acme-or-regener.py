# -*- coding: utf-8 -*-

import os
import tempfile
import pytest
import acme
from certbot import Certle, certmanager

class TestRenewCert:
    def test_renew_cert_success(self):
        # Create a temporary cert for testing
        with tempfile.TemporaryDirectory() as tmpdir:
            cert_file = os.path.join(tmpdir, 'cert.pem')
            key_file = os.path.join(tmpdir, 'key.pem')

            # Generate a self-signed cert
            cert = Certle(self, cert_file, key_file, {'key_size': 2048})

            # Renew the cert
            cert.renew_cert()

            # Check if the cert was renewed successfully
            assert os.path.exists(cert_file)
            assert os.path.exists(key_file)

    def test_renew_cert_failure(self):
        # Test that an error is raised when renewing a non-existent cert
        with pytest.raises(acme.Error):
            cert = Certle(self, 'non_existent_cert.pem', 'key.pem', {'key_size': 2048})
            cert.renew_cert()
