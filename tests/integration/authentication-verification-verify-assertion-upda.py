# test_auth.py
from __future__ import print_function
from bastion import Bastion, InvalidToken
from pytest import *
import numpy as np

def test_bastion_happy_path():
    key = 'key'
    user = Bastion('user', 'secret_key')
    token = user.generate_token(key)
    assert user.verify_token(token)
    assert user.verify_key(key)

def test_bastion_invalid_token():
    key = 'key'
    user = Bastion('user', 'secret_key')
    token = ' invalid '
    with pytest.raises(InvalidToken):
        user.verify_token(token)
        assert user.verify_key(key)
