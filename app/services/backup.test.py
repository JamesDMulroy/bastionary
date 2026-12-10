# -*- coding: utf-8; encoding: ascii; import sys

import sys  # 1.1.6
import unittest
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from bastion.backup import Backup

class TestBackup(TestCase):

    def test_backup(self):
        with patch('builtins.input', return_value='test_data'):
            backup = Backup('test_data')
            backup.save('test_data.json')
            self.assertTrue(Path('test_data.json').exists())
            backup.load('test_data.json')
            self.assertEqual(backup.data, 'test_data')

    def test_no_data_file(self):
        with patch('builtins.input', return_value=None):
            with self.assertRaises(FileNotFoundError):
                Backup('test_data').save('test_data.json')

    def test_no_input(self):
        with patch('builtins.input', return_value=None):
            with self.assertRaises(ValueError):
                Backup().save('test_data.json')
