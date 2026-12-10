# -*- coding: utf-8 -*-

import unittest
import json
import os
import sys
import sqlite3
from alembic import db
from alembic import compliance
from testutil import setup_test_db
from testutil import run_sql

class TestRowLevelSecurityIntegration(db.Base):
    def setup(self):
        self.conn = setup_test_db()

    def test_row_level_security(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # create a new row-level security policy that restricts access to only 'test1'
        compliance.create_row_level_security_policy(conn,
            'my_policy',
            'SELECT * FROM test WHERE name = \'test1\';')

        # try to read the restricted table
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that the restricted row is returned
        row = cursor.fetchone()
        results.append(row)

        # test that the unrestricted row is not returned
        cursor = db.execute_alembic_sql('SELECT * FROM test WHERE name = \'test2\';')
        row = cursor.fetchone()
        results.append(row)

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            None,
            (2, 'test2', 1)
        ]
        assert results == expected_results

    def test_row_level_security_no_policy(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # try to read the restricted table
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that both rows are returned
        row = cursor.fetchone()
        results.append(row)

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            (2, 'test2', 1)
        ]
        assert results == expected_results

    def test_row_level_security_policy_not_installed(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # try to read the restricted table without installing the policy
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            (2, 'test2', 1)
        ]
        assert results == expected_results

    def test_row_level_security_restricted_to_user(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # create a new user
        db.execute_alembic_sql('CREATE USER restricted_user WITH PASSWORD \'password\';')

        # grant select on the table to the user
        db.execute_alembic_sql('GRANT SELECT ON table test TO restricted_user;')

        # create a new row-level security policy that restricts access to only 'test1'
        compliance.create_row_level_security_policy(conn,
            'my_policy',
            'SELECT * FROM test WHERE name = \'test1\';')

        # set the policy to be restricted to the user
        db.execute_alembic_sql('SET ROLE restricted_user FOR my_policy ON table test;')

        # try to read the restricted table as restricted user
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that the restricted row is returned
        row = cursor.fetchone()
        results.append(row)

        # test that the unrestricted row is not returned
        cursor = db.execute_alembic_sql('SELECT * FROM test WHERE name = \'test2\';')
        row = cursor.fetchone()
        results.append(row)

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            None,
            (2, 'test2', 1)
        ]
        assert results == expected_results

    def test_row_level_security_restricted_to_group(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # create a new group
        db.execute_alembic_sql('CREATE GROUP restricted_group;')

        # grant select on the table to the group
        db.execute_alembic_sql('GRANT SELECT ON table test TO restricted_group;')

        # create a new row-level security policy that restricts access to only 'test1'
        compliance.create_row_level_security_policy(conn,
            'my_policy',
            'SELECT * FROM test WHERE name = \'test1\';')

        # set the policy to be restricted to the group
        db.execute_alembic_sql('SET ROLE restricted_group FOR my_policy ON table test;')

        # try to read the restricted table as member of the restricted group
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that the restricted row is returned
        row = cursor.fetchone()
        results.append(row)

        # test that the unrestricted row is not returned
        cursor = db.execute_alembic_sql('SELECT * FROM test WHERE name = \'test2\';')
        row = cursor.fetchone()
        results.append(row)

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            None,
            (2, 'test2', 1)
        ]
        assert results == expected_results

    def test_row_level_security_restricted_to_user_and_group(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # create a new user and group
        db.execute_alembic_sql('CREATE USER restricted_user WITH PASSWORD \'password\';')
        db.execute_alembic_sql('CREATE GROUP restricted_group;')

        # grant select on the table to the user and group
        db.execute_alembic_sql('GRANT SELECT ON table test TO restricted_user;')
        db.execute_alembic_sql('GRANT SELECT ON table test TO restricted_group;')

        # create a new row-level security policy that restricts access to only 'test1'
        compliance.create_row_level_security_policy(conn,
            'my_policy',
            'SELECT * FROM test WHERE name = \'test1\';')

        # set the policy to be restricted to the user and group
        db.execute_alembic_sql('SET ROLE restricted_user FOR my_policy ON table test;')
        db.execute_alembic_sql('SET ROLE restricted_group FOR my_policy ON table test;')

        # try to read the restricted table as member of the restricted group
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that the restricted row is returned
        row = cursor.fetchone()
        results.append(row)

        # test that the unrestricted row is not returned
        cursor = db.execute_alembic_sql('SELECT * FROM test WHERE name = \'test2\';')
        row = cursor.fetchone()
        results.append(row)

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            None,
            (2, 'test2', 1)
        ]
        assert results == expected_results

    def test_row_level_security_policy_name_collision(self):
        conn = self.conn
        run_sql(conn, 'CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, value INTEGER);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test1\', 1);')
        run_sql(conn, 'INSERT INTO test (name, value) VALUES (\'test2\', 1);')

        # create a new row-level security policy that restricts access to only 'test1'
        compliance.create_row_level_security_policy(conn,
            'my_policy',
            'SELECT * FROM test WHERE name = \'test1\';')

        # try to read the restricted table
        cursor = db.execute_alembic_sql('SELECT * FROM test;')

        results = []

        # test that the restricted row is returned
        row = cursor.fetchone()
        results.append(row)

        # test that the unrestricted row is not returned
        cursor = db.execute_alembic_sql('SELECT * FROM test WHERE name = \'test2\';')
        row = cursor.fetchone()
        results.append(row)

        # test that the results are equal to the expected
        expected_results = [
            (1, 'test1', 1),
            None,
            (2, 'test2', 1)
        ]
        assert results == expected_results

if __name__ == '__main__':
    if not os.path.exists('testdb'):
        os.makedirs('testdb')
    with open('testdb/test_row_level_security_integration.py', 'w') as f:
        f.write('\n'.join([__import__(__name__).__dict__['__test__'].__dict__['__init__'].__code__.co_fingerprint__().__repr__()]))
    sys.exit()
