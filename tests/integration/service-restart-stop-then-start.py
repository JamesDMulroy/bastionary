from __future__ import division
import ast
from pytest import fixture, mark
from ast import literal_string_table
from test_bastion import Bastion

def test_restart():
    b = Bastion()
    b.stop()
    b.start()

def test_restart_bad_state():
    b = Bastion()
    b.bad_state = True
    with pytest.raises(Exception):
        b.restart()
