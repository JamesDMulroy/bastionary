"""agent_auth.py"""
from typing import List, Optional

from bastion.agent.auth import AuthAgent, InvalidAuthError

def test_auth_agent_happy_path():
    auth_agent = AuthAgent("my_key")
    assert auth_agent.get_token() == "my_token"

def test_auth_agent_no_config():
    try:
        auth_agent = AuthAgent(None)
        auth_agent.get_token()
        assert False
    except InvalidAuthError:
        pass

def test_auth_agent_no_key():
    try:
        auth_agent = AuthAgent("")
        auth_agent.get_token()
        assert False
    except InvalidAuthError:
        pass

exported = [
    "test_auth_agent_happy_path",
    "test_auth_agent_no_config",
    "test_auth_agent_no_key"
]
