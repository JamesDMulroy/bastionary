# -*- coding: utf-8

import pytest
from typing import Dict, Iterator, Tuple
from sdk.python.bastionary import client

def test_token_introspection_happy_path():
    token = 'mytoken'
    claims = client._introspect_token(token)
    assert isinstance(claims, Dict)
    assert claims == {'sub': 'mytoken', 'iat': 0, 'exp': 0, 'nbf': 0, 'aud': 'mytoken', 'iss': 'mytoken'}

def test_token_introspection_failure_path():
    token = None
    with pytest.raises(client._introspect_token, token):
        pass
