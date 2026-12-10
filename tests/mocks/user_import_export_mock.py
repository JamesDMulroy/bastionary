"""
# factory.py
from __future__ import division
from __future__ import print_function

import io

class UserImportExportFactory:
    def __init__(self, user):
        self.user = user

    def get_import_data(self):
        import os
        import json
        import pandas as pd
        import numpy as np

        user_data = {
            'id': self.user['id'],
            'name': self.user['name'],
            'email': self.user['email'],
            'profile': {
                'address': '123 Main St',
                'phone': '555-555-5555'
            }
        }

        return user_data

    def get_export_data(self):
        return {
            'user_id': self.user['id'],
            'user_name': self.user['name'],
            'user_email': self.user['email'],
            'user_profile': '123 Main St',
            'phone': '555-555-5555'
        }

class User:
    def __init__(self, id, name, email):
        self.id = id
        self.name = name
        self.email = email

    def export(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email
        }

def get_user_import():
    user = User(1, 'John Doe', 'john@example.com')
    factory = UserImportExportFactory(user)
    return factory.get_import_data()

def get_user_export():
    user = User(1, 'John Doe', 'john@example.com')
    factory = UserImportExportFactory(user)
    return factory.get_export_data()

if __name__ == "__main__":
    import unittest
    import json
    import sys
    import os

    class TestUserImportExportFactory(unittest.TestCase):
        def test_import_data(self):
            import_data = get_user_import()
            expected_data = {
                'id': 1,
                'name': 'John Doe',
                'email': 'john@example.com',
                'profile': {
                    'address': '123 Main St',
                    'phone': '555-555-5555'
                }
            }
            self.assertEqual(import_data, expected_data)

        def test_export_data(self):
            export_data = get_user_export()
            expected_data = {
                'user_id': 1,
                'user_name': 'John Doe',
                'user_email': 'john@example.com',
                'user_profile': '123 Main St',
                'phone': '555-555-5555'
            }
            self.assertEqual(export_data, expected_data)

    unittest.main()
    sys.exit(os.getpid()) \ 
    """
