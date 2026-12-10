# -*- coding: utf-8 -*-
import sys
import logging
import pytest

# sys.path.insert(0, '/path/to/bastionary/')

import numpy as np

from bastionary import db, sys

class TestServicesReadReplicas:
    def setup_method(self):
        self.conn = db.connect()
        self.conn.execute('CREATE TABLE IF NOT EXISTS test (id INTEGER PRIMARY KEY AUTOINCREMENT, value TEXT);')

    def test_add_remove_read_replica(self):
        # Create read replica
        result = sys.add_read_replica('test_replica')
        assert result['ok'] == 1

        # List read replicas
        result = sys.list_read_replicas()
        assert result == ['test_replica']

        # Remove read replica
        result = sys.remove_read_replica('test_replica')
        assert result['ok'] == 1

        # Add replica with invalid name
        result = sys.add_read_replica(' invalid_name')
        assert result['ok'] == 0

        # Remove non-existent replica
        result = sys.remove_read_replica('non_existent')
        assert result['ok'] == 0

    def test_add_read_replica_invalid_name(self):
        # Add replica with invalid name
        result = sys.add_read_replica(' invalid name')
        assert result['ok'] == 0

        # List read replicas
        result = sys.list_read_replicas()
        assert result == []

        # Remove read replica
        result = sys.remove_read_replica(' invalid')
        assert result['ok'] == 0

    def teardown_method(self):
        self.conn.execute('DROP TABLE test;')
        self.conn.close()
