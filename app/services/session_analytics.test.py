from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import numpy as np
import pytest
import session_analytics

def test_happy_path():
    session = session_analytics.create_session()
    session.add_item('item1')
    result = session.get_session_data()
    assert result == {'item1': 1}

def test_empty_session():
    session = session_analytics.create_session()
    assert session.get_session_data() == {}

def test_add_none_value():
    session = session_analytics.create_session()
    session.add_item('item1', None)
    result = session.get_session_data()
    assert result == {'item1': 0}
