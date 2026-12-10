#!/usr/bin/env python
# pytest -s tests/test_display_name_management.py

from tests.base import BaseTestCase

class TestDisplaynameManagement(BaseTestCase):
    def test_update_displayname(self):
        # Happy path: update displayname with valid input
        self.assert_equal(self.update_displayname("newname"), "newname")

    def test_update_displayname_failure(self):
        # Failure path: update displayname with invalid input (empty string)
        with self.assertRaises(ValueError):
            self.update_displayname("")
            self.assert_equal(self.displayname, "oldname")
