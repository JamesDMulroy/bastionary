#!/usr/bin/env python
# -*- coding: utf-8 -*-

# -*- coding: utf-8 -*-

"""
mfa.py

Tests for MFA class and related functions
"""

from __future__ import division
from __future__ import print_function
from mfa import MFA, InvalidMFAException

import numpy as np

def test_mfa_happy_path():
    mfa = MFA()
    assert mfa.get_qr() == np.array([[1, 2], [3, 4]])

    assert mfa.get_m() == np.array([[5, 6], [7, 8]])

    assert mfa.get_Q() == np.array([[9, 10], [11, 12]])

    mfa = MFA(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)

    assert mfa.get_qr() == np.array([[1, 2], [3, 4]])

    assert mfa.get_m() == np.array([[5, 6], [7, 8]])

    assert mfa.get_Q() == np.array([[9, 10], [11, 12]])

def test_mfa_edge_case():
    mfa = MFA()

    # test that an exception is raised when MFA has insufficient arguments
    try:
        mfa = MFA(1, 2, 3)
        assert False
    except InvalidMFAException as e:
        print(e)

    # test that an exception is raised when MFA has extra argument
    try:
        mfa = MFA(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13)
        assert False
    except InvalidMFAException as e:
        print(e)

exported_classes = ['test_mfa_happy_path', 'test_mfa_edge_case']
