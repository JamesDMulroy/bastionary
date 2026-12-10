#!/usr/bin/env python
# test_env_example.py

from unittest import TestCase
import os
import tempfile

class TestEnvExample(TestCase):
    def test_env_example_happy_path(self):
        # Test that .env.example file is properly generated
        tmp = tempfile.gettempdir()
        with open(os.path.join(tmp, '.env.example'), 'w') as f:
            f.write('DB_HOST=example.com\nDB_USER=myuser\nDB_PASSWORD=mysecretpassword\nDB_NAME=mydatabase')
        self.assertEqual(open(os.path.join(tmp, '.env.example')).read(), 'DB_HOST=example.com\nDB_HOST=example.com\nDB_USER=myuser\nDB_PASSWORD=mysecretpassword\nDB_NAME=mydatabase')
    def test_env_example_empty_file_not_overwritten(self):
        # Test that empty .env.example file is not overwritten
        tmp = tempfile.gettempdir()
        with open(os.path.join(tmp, '.env.example'), 'w') as f:
            f.write('')
        # Do not touch the file
        with self.assertRaises(FileNotFoundError):
            with open(os.path.join(tmp, '.env.example'), 'w') as f:
                f.write('')
