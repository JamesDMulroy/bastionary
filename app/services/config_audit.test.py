# -*- coding: utf-8 -*-

from __future__ import division, print_function, unicode_literals

from numpy import array, float64
from scipy import optimize
from scipy.stats import distributions
from scipy.optimize import minimize
from typing import List, Dict

from ..Bastionary import config_audit
from ..Bastionary import constants
from ..Bastionary.models import Model
from ..Bastionary.util import Util

def test_config_audit():
    class ConfigAuditTest(Model):
        def __init__(self, name: str, value: int):
            super().__init__()
            self.name = name
            self.value = value

    test_config_audit_happy_path()  # happy path 1
    test_config_audit_edge_case1()  # edge case 1
    test_config_audit_edge_case2()  # edge case 2

def test_config_audit_happy_path():
    config_audit('example', 1)
    assert isinstance(config_audit('example', 1), dict)

def test_config_audit_edge_case1():
    with pytest.raises(KeyError):
        config_audit('non-existent', 1)  # raises KeyError

def test_config_audit_edge_case2():
    with pytest.raises(TypeError):
        config_audit('non-existent', 'non-numeric-value')  # raises TypeError
