# -*- coding: utf-8 -*-
import pytest
from datetime import datetime
from freezr.models import Session, User
from freezr.db import db
from freezr.db import get_session

@pytest.mark.parametrize(
    "username, password, session_id, result",
    [
        ("john", "john", "123", True),
        ("john", "john", "abc", False)
    ]
)
def test_get_session(username, password, session_id, result):
    # Create a new session
    new_session = Session(
        user=User(username, "john", "123", "123"),
        login_time=datetime.now(),
        last_activity_time=datetime.now()
    )
    db.session.add(new_session)
    db.session.commit()
    assert get_session(username, password, session_id) == result
