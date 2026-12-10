from __future__ import division

import feature_flags
import pytest
import numpy as np
import pandas as pd

def test_feature_flags_happy_path():
    flag1 = feature_flags.get_flag('flag1')
    assert flag1 == True

    flag2 = feature_flags.get_flag('flag2')
    assert flag2 == True

def test_feature_flags_edge_case_flag_not_found():
    flag3 = feature_flags.get_flag('flag3')
    assert flag3 == False

def test_feature_flags_edge_case_flag_none_value():
    flag4 = feature_flags.get_flag('flag4')
    assert flag4 == None
