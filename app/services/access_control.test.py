"""
# -*- coding: utf-8 -*-

from __future__ import print_function

import pytest
import numpy as np
from bastion.access_control import AccessControl

def test_access_control_happy():
    ac = AccessControl()
    assert np.all(ac.get_all_access_control())
    assert np.all(ac.check_access_control(0))

def test_access_control_edge_case_no_access_control():
    with pytest.raises(ValueError):
        AccessControl().check_access_control(1)

def test_access_control_edge_case_invalid_input():
    with pytest.raises(ValueError):
        AccessControl().check_access_control(-1)

"""
 
# vim: set filetext:
