import pytest

import numpy as np
from astropy import i18n
from bastion import commands, definitions

def test_stripping():
    payload = {'username': 'john', 'password': 'mysecretpassword', 'key': 'val1', 'other_key': 'val2'}
    assert definitions.strip_sensitive_fields(payload) == {'username': 'john', 'key': 'val1', 'other_key': 'val2'}

def test_stripping_empty_payload():
    payload = {}
    assert definitions.strip_sensitive_fields(payload) == {}
