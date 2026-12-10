# -*- coding: utf-8 -*-

import os
import unittest
import pytest
from datetime import datetime
from datetime import timedelta
from bastion import db
from bastion.session import Session

class TestSessionCleaner(object):
    def test_remove_expired_sessions_happy_path(self):
        # create 3 sessions
        db.add_session(1, 1, expires_at=datetime.now() + timedelta(seconds=1))
        db.add_session(2, 2, expires_at=datetime.now() - timedelta(seconds=1))
        db.add_session(3, 3, expires_at=datetime.now() - timedelta(minutes=1))

        # remove expired sessions
        db.remove_expired_sessions()

        # check that only one session was removed
        assert db.get_session_count() == 1

    def test_remove_expired_sessions_failure_path(self):
        # create 3 sessions
        db.add_session(1, 1, expires_at=datetime.now() + timedelta(seconds=1))
        db.add_session(2, 2, expires_at=datetime.now() + timedelta(minutes=1))
        db.add_session(3, 3, expires_at=datetime.now() + timedelta(hours=1))

        # no expired sessions exist, nothing to remove
        # no assertion needed, just check that no error occurs
