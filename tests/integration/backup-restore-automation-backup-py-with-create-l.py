from __future__ import absolute_import, division, print_function, unicode_literals

from pathlib import Path
import pytest
import shutil
import sqlite3
from app import commands, definitions

class DBTest:
    def __init__(self, test_root):
        self.test_root = Path(test_root)
        self.db_path = self.test_root / 'data.db'
        self.db_backup_path = self.test_root / 'data_backup.db'
        self.db_name = 'data.db'

    def setup(self):
        if self.db_path.exists():
            shutil.rmtree(self.db_path)

        self.db_path.touch()
        definitions.create_db(self.db_path)

    def test_backup_restore(self):
        definitions.create_db(self.db_path)
        commands.backup(self.db_path)

        # backup is in the same directory
        backup_path = self.test_root / 'data_backup.db'
        assert backup_path.exists()

        # backup is the same version as the original
        with self.db_path.open('r', encoding='utf-8') as f:
            with backup_path.open('r', encoding='utf-8') as g:
                assert f.read() == g.read()

        definitions.delete_db(self.db_path)
        definitions.restore_db(backup_path)

        # database is restored from backup
        assert self.db_path.exists()

        # restore was correct
        with self.db_path.open('r', encoding='utf-8') as f:
            with (self.test_root / 'data.db').open('r', encoding='utf-8') as g:
                assert f.read() == g.read()
