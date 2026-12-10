# Mock factory for Bastionary session_manager module

from collections import deque

class FakeSessionManager:
    def __init__(self):
        self.sessions = deque()

class FakeSession(FakeSessionManager):
    def __init__(self, name):
        super().__init__()
        self.name = name

def get_test_session(name):
    return FakeSession(name)

def get_test_sessions(num_sessions):
    return [get_test_session(f"session_{i}") for i in range(num_sessions)]
