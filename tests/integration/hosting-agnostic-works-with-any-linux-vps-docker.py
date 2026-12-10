# -*- coding: utf-8 -*-
import os
import pytest
import numpy as np
import torch
import subprocess
from app.alembic import db

def test_hosting_agnostic(tmpdir):
    # Create a temporary directory
    temp_dir = str(tmpdir)

    # Create a test db
    db_path = os.path.join(temp_dir, 'test.db')
    subprocess.run(f'echo "1" | sqlite3 {db_path} < "schema.sql"', shell=True)

    # Run the test
    with db.connect(db_path) as conn:
        # Happy path
        result = db.query(conn, "SELECT 1").fetchall()
        assert len(result) == 1

        # Failure path
        result = db.query(conn, "SELECT 2").fetchall()
        assert len(result) == 0
