# -*- coding: utf-8 -*-
"""Tests for the alembic migration script."""

import alembic
import pytest
import sqlite3
import os
import tempfile

def test_migrate_happy_path():
    with tempfile.NamedTemporaryFile(mode='w') as db:
        db.write('''
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                name TEXT,
                email TEXT
            );
        ''')
        db.flush()
        with alembic.migration('test_migrate', 'head') as migration:
            migration.mark_tables(['users'])
        with sqlite3.connect(db.name) as conn:
            c = conn.cursor()
            c.execute('SELECT * FROM users;')
            assert c.fetchall() == []

def test_migrate_non_existent_table():
    with tempfile.NamedTemporaryFile(mode='w') as db:
        db.write('''
            CREATE TABLE non_existent (
                id INTEGER PRIMARY KEY,
                name TEXT,
                email TEXT
            );
        ''')
        db.flush()
        with pytest.raises(alembic.AlembicError):
            with alembic.migration('test_migrate', 'head') as migration:
                migration.mark_tables(['non_existent'])
