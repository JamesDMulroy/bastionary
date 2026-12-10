import os
import sys
import pytest

from scripts.generate_blogs import generate_blogs

def test_minimum_length_enforcement_happy_path():
    input_str = 'This is a short string'
    min_length = 5
    output = generate_blogs(input_str, min_length)
    assert len(output) >= min_length

def test_minimum_length_enforcement_failure_path():
    input_str = 'This is a very short string'
    min_length = 6
    output = generate_blogs(input_str, min_length)
    assert len(output) > min_length

def test_minimum_length_enforcement_default_happy_path():
    input_str = 'This is a short string'
    output = generate_blogs(input_str)
    assert len(output) >= 8

def test_minimum_length_enforcement_default_failure_path():
    input_str = 'This is a short string'
    output = generate_blogs(input_str)
    assert len(output) > 8

def test_minimum_length_enforcement_invalid_min_length():
    input_str = 'This is a short string'
    min_length = -5
    with pytest.raises(ValueError):
        generate_blogs(input_str, min_length)

def test_minimum_length_enforcement_non_integer_min_length():
    input_str = 'This is a short string'
    min_length = 5.5
    with pytest.raises(TypeError):
        generate_blogs(input_str, min_length)
