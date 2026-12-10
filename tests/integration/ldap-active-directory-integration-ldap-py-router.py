from __future__ import absolute_import
from __future__ import division

import unittest
import ldap3

class TestLdapRouter(unittest.TestCase):

    def test_ldap_auth_happy_path(self):
        # Test a happy-path case with valid username and password
        response = ldap3.router.ldap_auth("username", "password")
        self.assertEqual(response, "success")

    def test_ldap_auth_invalid_password(self):
        # Test a failure-path case with invalid password
        response = ldap3.router.ldap_auth("username", "wrongpassword")
        self.assertEqual(response, "invalid_credentials")
