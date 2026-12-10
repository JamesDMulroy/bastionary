from unittest import TestCase
from db_admin import db_admin
import numpy
import pandas as pd
import sqlite3

# Happy path
class TestAdminDb:
    def test_admin_db(self):
        conn = db_admin.create_connection('test.db')
        self.assertEqual(conn.name, 'test.db')
        self.assertEqual(conn.version, 1)

# Edge case: non-existant DB
class TestAdminDbEdgeCase1:
    def test_non_existant_db(self):
        with self.assertRaises(Exception):
            db_admin.create_connection('non_existant.db')

# Edge case: DB already in use
class TestAdminDbEdgeCase2:
    def test_db_already_in_use(self):
        with self.assertRaises(db_admin.DatabaseAlreadyInUse):
            db_admin.create.pet_db('used.db')
            db_admin.create_connection('used.db')
