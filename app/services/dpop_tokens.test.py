"""Test DpopTokens."""
from __future__ import absolute_import, division, print_function, unicode_literals
from typing import Any, Dict, List, Optional
from . import dpop_tokens
import numpy as np
import pytest

def test_dpop_tokens_happy_path():
    tokens = dpop_tokens.tokenize("1 + 1")
    assert tokens == ["1", " + ", "1"]

def test_dpop_tokens_empty_string():
    tokens = dpop_tokens.tokenize("")
    assert tokens == []

def test_dpop_tokens_none():
    with pytest.raises(TypeError):
        dpop_tokens.tokenize(None)
