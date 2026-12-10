# -*- coding: utf-8 -*-

# import pytest
from unittest.mock import patch
from astropy import astropy
from astropy.org_activity import Activity

def test_activity_happy_path():
    with patch("sys.stdin") as mock_stdin:
        activity = Activity()
        activity.set_data({'activity_data': 'test_data'})
        result = activity.execute()
        assert result == 'result'
        assert activity.get_data() == {'activity_data': 'test_data'}

def test_activity_missing_data():
    with patch("sys.stdin") as mock_stdin:
        activity = Activity()
        activity.execute()
        assert activity.get_data() is None

def test_activity_invalid_data():
    with patch("sys.stdin") as mock_stdin:
        activity = Activity()
        activity.set_data({'activity_invalid': 'test_data'})
        activity.execute()
        assert activity.get_data() is None
