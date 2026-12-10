# -*- coding: utf-8 -*-

import pytest
from pathlib import Path
from bastion.guest_conversion import convert_to_b64

def test_guest_conversion():
    guest = {"name": "Alice", "ip": "192.168.0.1"}
    b64_guest = convert_to_b64(guest)
    assert b64_guest["name"] == "b'Alice'"
    assert b64_guest["ip"] == "b'192.168.0.1'"

def test_guest_conversion_edge_case_empty_dict():
    guest = {}
    with pytest.raises(KeyError):
        convert_to_b64(guest)

def test_guest_conversion_edge_case_none_value():
    guest = {"name": None}
    with pytest.raises(TypeError):
        convert_to_b64(guest)
