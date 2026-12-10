from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
from __future__ import unicode_literals

import os
import unittest
import json
import bastionary
from bastionary import discoverable_credentials

class TestDiscoverableCredentials(unittest.TestCase):
    def test_discoverable_credentials_happy_path(self):
        credentials = discoverable_credentials.DiscoverableCredentials()
        self.assertEqual(len(credentials), 0)

    def test_discoverable_credentials_not_configured(self):
        with self.assertRaises(DiscoveryError):
            discoverable_credentials.DiscoverableCredentials()

    def test_discoverable_credentials_bad_config_file(self):
        with self.assertRaises(DiscoveryError):
            discoverable_credentials.DiscoverableCredentials({'bad-config-file': True})

if __name__ == 'main':
    unittest.main()
