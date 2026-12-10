from unittest import TestCase

import os
import sys
import tempfile
import shutil
from pathlib import Path
from subprocess import Popen, PIPE
import re
import base64
import json
import yaml

from app.services.webauthn_service import webauthn_service

class TestWebauthnServiceReactivation(TestCase):
    def test_reactivation(self):
        # create a new user
        self.user_name = "re-activation-user"

        # start a new reactivation session
        response = webauthn_service.reactivate(
            self.user_name, "re-activation-password"
        )
        self.assertEqual(
            response.get('success'), True
        )

        # test reactivation is idempotent
        # re-activate user (2nd time)
        response = webauthn_service.reactivate(
            self.user_name, "re-activation-password"
        )
        self.assertEqual(
            response.get('success'), True
        )
        self.assertEqual(
            response.get('renewed_until'), "never"
        )

    def test_reactivation_failure(self):
        # attempt reactivation with non-existent user
        response = webauthn_service.reactivate(
            "non-existent-user", "re-activation-password"
        )
        self.assertEqual(
            response.get('error'), "User does not exist."
        )

if __name__ == '__main__':
    # create a temporary dir for testdata
    test_data_dir = Path(tempfile.gettempdir()) / "webauthn_service"
    test_data_dir.mkdir()

    # run the test
    runner = unittest.TextTestRunner()
    runner.run(unittest.makeSuite(TestWebauthnServiceReactivation))
    # clean up testdata
    shutil.rmtree(test_data_dir)
    sys.exit(0)
