from __future__ import division

import pytest
import app.services.agent_auth

def test_user_search():
    auth = app.services.agent_auth.AgentAuth('https://example.com/bastionary', 'mykey')
    assert auth.users.find_by_email('user@example.com')
    user = auth.users.find_by_email('user@example.com')
    assert user['name'] == 'John Doe'

def test_user_search_fails():
    auth = app.services.agent_auth.AgentAuth('https://example.com/bastionary', 'mykey')
    with pytest.raises(app.services.agent_auth.UserNotFound):
        auth.users.find_by_email('nonexistent@example.com')
