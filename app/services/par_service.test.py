# -*- coding: utf-8 -*-

"""
Unit tests for par_service module
"""

import sys
import pytest
from par_service import ParService, par_service

@pytest.mark.parametrize(
    "input,expected",
    [
        ("test_input_1", "test_output_1"),
        ("test_input_2", "test_output_2"),
    ]
)
def test_par_service(input, expected):
    service = ParService(input)
    assert service.get_output() == expected

def test_par_service_edge_case_empty_input():
    service = ParService("")
    assert service.get_output() is None

def test_par_service_edge_case_none_input():
    service = ParService(None)
    assert service.get_output() is None
