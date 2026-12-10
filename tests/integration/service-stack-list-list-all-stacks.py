import pytest

from pathlib import Path

from bastion import app

def test_get_all_stacks_happy_path():
    stack = app.get_stack_list()
    assert isinstance(stack, list)
    assert len(stack) >= 0

def test_get_all_stacks_failure_path():
    with pytest.raises(Exception):
        app.get_stack_list()
