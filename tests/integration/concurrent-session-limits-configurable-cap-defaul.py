# -*- coding: utf-8 -*-

import pytest
import os
from bastion.session_limits import SessionLimits

def test_concurrent_session_limits_happy_path():
    # Create a mock session with a cap of 10
    session = SessionLimits(10)
    # Create two new sessions
    session1 = SessionLimits(1)
    session2 = SessionLimits(1)
    # Start both sessions
    session1.start()
    session2.start()
    # Check that there are 2 active sessions
    assert 2 == session.num_active_sessions
    # Close the first session
    session1.close()
    # Check that there is 1 active session left
    assert 1 == session.num_active_sessions

def test_concurrent_session_limits_failure_path():
    # Create a mock session with a cap of 10
    session = SessionLimits(2)
    # Create two new sessions
    session1 = SessionLimits(1)
    session2 = SessionLimits(1)
    # Start both sessions
    session1.start()
    session2.start()
    # Check that the session with id 1 is closed due to overage
    assert 1 == session.closed_session_ids[0]
