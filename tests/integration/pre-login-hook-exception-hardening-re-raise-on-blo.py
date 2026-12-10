from unittest.mock import MagicMock
import pytest

@pytest.fixture
def session():
    from app import commands, context
    session = commands.Session()
    session.initialize()
    return session

def test_prelogin_hook_happy_path(session):
    session.register_prelogin_hook('myhook')
    with pytest.raises(commands.HardHookException):
        session.run_command('mycommand')

def test_prelogin_hook_re_raise_on_block(session):
    with pytest.raises(commands.HardHookException):
        with pytest.warns.warn(
            UserWarning, 'mycommand', session):
            session.register_prelogin_hook('myhook')
            session.run_command('mycommand')
