from typing import List, Dict

from pytest import main
from . import bastion

def test_pure_possibility():
    def make_test_possibility(data: List, expected: List):
        result = bastion.presence.PurePossibility(data)
        assert result == expected

    # Happy path test
    make_test_possibility([1, 2, 3, 4], [True, True, True, False])

    # Edge case: empty list test
    make_test_possibility([], [])

    # Edge case: single-element list test
    make_test_possibility([1], [True])

def test_possibility():
    def make_test_possibility(data: List, expected: List):
        result = bastion.presence.Possibility(data)
        assert result == expected

    # Happy path test
    make_test_possibility([1, 2, 3, 4], [0.5, 0.75, 0.25, 0.5])

    # Edge case: empty list test
    make_test_possibility([], [])

    # Edge case: single-element list test
    make_test_possibility([1], [0.0])
