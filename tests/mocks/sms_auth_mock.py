from typing import Dict, List, Optional

class SmsAuth:
    class _MockUser:
        def __init__(self, user_id: int, username: str, email: str) -> None:
            self.user_id = user_id
            self.username = username
            self.email = email

    def get_user(self, user_id: int) -> Optional[_MockUser]:
        return _MockUser(user_id, 'test_user', 'test@example.com')

class MockSession:
    def __init__(self, user_id: int, username: str, email: str) -> None:
        self.user_id = user_id
        self.username = username
        self.email = email

    def get_data(self, user_id: int) -> Dict:
        return {'user_id': self.user_id, 'username': self.username, 'email': self.email}

class MockFactory:
    def get_session(self, user_id: int) -> MockSession:
        return MockSession(user_id, 'test_user', 'test@example.com')

    def get_user(self, user_id: int) -> SmsAuth._MockUser:
        return SmsAuth.get_user(user_id)

def get_sms_auth_factory() -> MockFactory:
    return MockFactory()
