import unittest
from app.services.feature_flags import get_role
from app.services.feature_flags import GROUPS

class TestIdpGroupToRoleMapping(unittest.TestCase):

    def test_happy_path(self):
        expected_role = get_role('default_group', 'default_app')
        self.assertEqual(expected_role, 'default_role')

    def test_invalid_app(self):
        with self.assertRaises(ValueError):
            get_role('default_group', 'invalid_app')

    def test_invalid_group(self):
        with self.assertRaises(KeyError):
            get_role('invalid_group', 'default_app')
