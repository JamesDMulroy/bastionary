# -*- coding: utf8

import unittest
import requests
import responses

from tests.utils import run_bastion
from app.commands import definitions

class TestUpdateCheckCommandTest(unittest.TestCase):
    def test_update_check_success(self):
        # Mock endpoint response
        with responses.RequestsMockDriver() as driver:
            driver.add_response(
                'http://example.com/updates',
                responses.Response(
                    status=200,
                    body='{"update": "available"}',
                    headers={'content-type': 'application/json'}
                )
            )

            # Run the command
            result = run_bastion(['tauri-app', 'update-check'])

            # Test the result
            self.assertIn('New update available', result)

    def test_update_check_failure(self):
        # Mock endpoint response
        with responses.RequestsMockDriver() as driver:
            driver.add_response(
                'http://example.com/updates',
                responses.Response(status=500, body='Internal Server Error')
            )

            # Run the command
            result = run_bastion(['tauri-app', 'update-check'])

            # Test the result
            self.assertIn('Error checking for updates', result)

if __name__ == '__main__':
    unittest.main()
