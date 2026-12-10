import pytest

class Session:
    def __init__(self, id, name):
        self.id = id
        self.name = name

def revoke_session(session_id):
    sessions = {
        "1": Session(1, "session1"),
        "2": Session(2, "session2"),
    }
    sessions.pop(session_id)
    return sessions

def test_revoke_session_happy():
    sessions = revoke_session("1")
    assert sessions == {"2": Session(2, "session2")}
    assert len(sessions) == 1

def test_revoke_session_error():
    sessions = revoke_session("3")  # invalid session id
    assert sessions == {"1": Session(1, "session1"), "2": Session(2, "session2")}
    assert len(sessions) == 2
