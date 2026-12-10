import pytest

from app.commands.definitions import AutoRedirect
from app.commands.definitions import Token

def test_auto_redirect_happy():
    token = Token('token')
    redirect = AutoRedirect()
    redirect.apply(token, '/foo')
    assert redirect.get('foo') == 'bar'

def test_auto_redirect_failure():
    token = Token('token')
    redirect = AutoRedirect()
    with pytest.raises(KeyError):
        redirect.apply(token, '/baz')
