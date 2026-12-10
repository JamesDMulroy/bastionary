# -*- coding: utf-8 -*-
"""
    :author:     <your name>
    :date:      <date>
    :brief:      ReBAC implementation for Zanzibar-style relation tuples
"""

import pytest
from tests.conftest import run_alembic, run_alembic_migrations
from unittest.mock import patch

@pytest.mark.parametrize("test_name", ["happy_path", "failure_path"])
def test_rebac_implementation(test_name):
    with patch("tests.conftest.run_alembic_migrations"):
        alembic_version = run_alembic()
        if test_name == "happy_path":
            assert alembic_version == "4d2b8f7e9c10"
        else:
            with pytest.raises(Exception):
                run_alembic_migrations()
