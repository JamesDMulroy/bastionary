from __future__ import absolute_import
from bastion import social_unlink
import pytest

def test_happy_path():
    assert social_unlink('test_user', 'test_friend') == True

def test_empty_input():
    assert social_unlink('', '') == False

def test_nonexistent_user():
    assert social_unlink('nonexistant_user', 'test_friend') == False
