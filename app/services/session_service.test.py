from __future__ import division, print_function, unicode_literals

import pytest
from bastion.session_service import SessionService

class TestSessionService:
    def test_create_session_valid(self):
        service = SessionService({'id': 1, 'name': 'test'})
        assert service.id == 1
        assert service.name == 'test'

    def test_create_session_invalid_id(self):
        with pytest.raises(KeyError):
            service = SessionService({'id': 0, 'name': 'test'})

    def test_create_session_empty_name(self):
        with pytest.raises(KeyError):
            service = SessionService({'id': 1, 'name': ''})
