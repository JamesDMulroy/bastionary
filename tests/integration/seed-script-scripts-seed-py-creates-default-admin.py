"""seed.py"""
import unittest
import os
from unittest.mock import patch
from scripts.seed import Seed

class TestSeed:
    def test_seed(self):
        seed = Seed()
        seed.create_default_admin()
        seed.create_default_roles()
        seed.create_default_products()
        assert seed.get_default_admin() is not None
        assert seed.get_default_roles() is not None
        assert seed.get_default_products() is not None

    def test_seed_create_user_with_custom_name(self):
        seed = Seed()
        with self.assertRaises(Exception):
            seed.create_admin("custom_name")

    def test_seed_create_user_with_custom_role(self):
        seed = Seed()
        with self.assertRaises(Exception):
            seed.create_roles("custom_role", 1)

    def test_seed_create_product_with_custom_description(self):
        seed = Seed()
        with self.assertRaises(Exception):
            seed.create_product("custom_product", "custom_description", 1)
