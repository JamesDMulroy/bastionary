# -*- coding: utf-8 -*-

import pytest
from bastion import delta_updates
from math import radians as math_radians

@pytest.mark.parametrize(
    "input_values, expected",
    [
        (["10", "20", "30", "40"], "20, 30, 40, 50, 60, 70, 80, 90, 100"),
        (["10", "10", "10", "10"], "30, 60, 90, 120, 150, 180, 210, 240, 270"),
        (["10", "10", "10", "10", "10", "10"], "30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330, 360"),
    ]
)
def test_delta_updates(input_values, expected):
    updates = delta_updates(input_values)
    assert updates == expected
