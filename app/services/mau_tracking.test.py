# -*- coding: utf-8 -*-

import pytest
from mau_tracking import tracking
from mau_tracking import _tracking

def test_tracking():
    def create_mock_data():
        data = {
            "timestamp": 1,
            "value": 2
        }
        return data

    def test_happy_path():
        data = create_mock_data()
        result = tracking.create(data)
        assert result == data

    def test_empty_dict():
        data = {}
        with pytest.raises(Exception):
            tracking.create(data)

    def test_none_value():
        data = { "timestamp": 1 }
        with pytest.raises(Exception):
            tracking.create(data)

    test_happy_path()
    test_empty_dict()
    test_none_value()
