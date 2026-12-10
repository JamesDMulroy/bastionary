# tests/test_backup.py
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest import TestCase

def run_backup(test_dir):
    backup_path = os.path.join(test_dir, 'backup')
    restore_path = os.path.join(test_dir, 'restore')
    subprocess.run(['python', 'app/services/backup.py', '--dir', test_dir, 
                '--backup', backup_path, '--target', restore_path])

class TestBackup(TestCase):
    def test_backup_happy_path(self):
        test_dir = tempfile.mkdtemp()
        os.makedirs(test_dir)
        run_backup(test_dir)
        self.assertTrue(os.path.exists(os.path.join(test_dir, 'restore.db')))
        shutil.rmtree(test_dir)

    def test_backup_failure_path(self):
        test_dir = tempfile.mkdtemp()
        os.makedirs(test_dir)
        with self.assertRaises(subprocess.CalledProcessError):
            run_backup(test_dir)
        self.assertTrue(os.path.exists(os.path.join(test_dir, 'restore.db')))
        shutil.rmtree(test_dir)
