# tests/test_revoke_all_sessions.py
from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import pytest
import ast
from typing import List
import os
from tests import utils
from app import commands
from app import definitions
from app import session
import numpy as np

def test_revoke_all_sessions_keep_current():
    # Create a new session
    sid = session.create_session()
    assert sid > 0

    # Revoke all sessions
    commands.revoke_all_sessions(keep_current=True)

    # Verify that the current session is still active
    assert session.get_current_session_id() == sid

def test_revoke_all_sessions_delete_current():
    # Create a new session
    sid = session.create_session()
    assert sid > 0

    # Revoke all sessions
    commands.revoke_all_sessions(keep_current=False)

    # Verify that the current session is deleted
    with pytest.raises(ast.SessionNotFound):
        session.get_current_session_id()
