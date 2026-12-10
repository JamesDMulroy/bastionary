from __future__ import division

import pytest
import numpy as np

from risk_engine import RiskEngine
from risk_engine import calculate_risk

# Test happy path
def test_happy_path():
    eng = RiskEngine('risk_engine_test.json')
    data = {'risk': 5.5, 'reward': 2.2, 'confidence': 0.7, 'time': 3.0}
    risk_value = calculate_risk(eng, data)
    assert risk_value == 1.5

# Test edge case 1: no risk in data
def test_no_risk():
    eng = RiskEngine('risk_engine_test.json')
    data = {'reward': 2.2, 'confidence': 0.7, 'time': 3.0}
    risk_value = calculate_risk(eng, data)
    assert risk_value == 0.0

# Test edge case 2: invalid data
def test_invalid_data():
    eng = RiskEngine('risk_engine_test.json')
    data = {'a': 'b'}
    with pytest.raises(Exception):
        calculate_risk(eng, data)
