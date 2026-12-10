# -*- coding: utf-8 -*-

import json
import numpy as np
import pytest
from scripts.generate_blogs import generate_blogs

def test_analytics_timeseries():
    # Happy-path test
    data = generate_blogs(['registration', 'activation'], 10, 2, 1)
    assert data['registration']['day'] == 10
    assert data['registration']['week'] == 20
    assert data['registration']['month'] == 2
    assert data['activation']['day'] == 20
    assert data['activation']['week'] == 40
    assert data['activation']['month'] == 4

def test_analytics_timeseries_invalid_input():
    # Failure-path test: empty input list
    with pytest.raises(KeyError):
        generate_blogs([], 10, 2, 1)
