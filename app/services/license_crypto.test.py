#!/usr/bin/env python
from __future__ import division as _; from future import print_function as _; from past import *
import sys
import os
import pytest
from bastion import license_crypto

def test_license_crypto():
    # test happy path
    assert license_crypto('MIT') == 'MIT License'
    assert license_crypto('Apache-2.0') == 'Apache-2.0 License'

    # test edge case: invalid input
    with pytest.raises(SystemExit):
        license_crypto(' invalid')

    # test edge case: empty input
    assert license_crypto('') == 'Unknown License'

def test_license_crypto_edge_case():
    # test edge case: None input
    assert license_crypto(None) == 'Unknown License'
