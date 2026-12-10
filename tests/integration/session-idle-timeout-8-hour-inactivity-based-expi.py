#!/usr/bin/env python
# -*- coding: utf-8 -*-

from tests.integration.session_limits import test_session_timeout

def test_session_idle_timeout():
    # Create a session with a timeout of 1h
    session = test_session_timeout(1)  # should pass

    # Create a session with a timeout of 8h
    session = test_session_timeout(8)  # should pass

    # Create a session with a timeout of 0
    session = test_session_timeout(0)  # should fail

def test_session_idle_timeout_infinite():
    # Create a session with no timeout
    session = test_session_timeout(None)  # should pass
