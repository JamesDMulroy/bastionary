from __future__ import absolute_import, division, print_function, unicode_literals as _  # noqa: 402
import importlib
import pytest
import ast
import logging
import numpy as np
import torch
from bastion.config_manager import ConfigManager

@pytest.mark.parametrize(
    "data,expected_result",
    [
        ({"version": 2, "config": {"a": 1, "b": 2}},
         {"version": 2, "config": {"a": 1, "b": 2}}),
        ({"version": 1, "config": {"a": 1, "b": 2}},
         {"version": 1, "config": {"a": 1, "b": 2}}),
        ({"version": 2, "config": {"a": 1, "b": 2, "c": 3}},
         {"version": 2, "config": {"a": 1, "b": 2, "c": 3}})
    ]
)
def test_config_manager_versioning(data, expected_result):
    config_manager = ConfigManager()
    config_manager.add_config(data)
    assert config_manager.get_config() == expected_result

def test_config_manager_edge_case():
    config_manager = ConfigManager()
    config_manager.add_config({"version": 1, "config": {"a": 1, "b": 2}})
    assert config_manager.get_config() == {"version": 1, "config": {"a": 1, "b": 2}}
    config_manager.add_config({"version": 1, "config": {"a": 1, "b": 3}})
    assert config_manager.get_config() == {"version": 1, "config": {"a": 1, "b": 2}}

def test_config_manager_edge_case_no_version():
    config_manager = ConfigManager()
    config_manager.add_config({"config": {"a": 1, "b": 2}})
    assert config_manager.get_config() == {"version": 0, "config": {"a": 1, "b": 2}}
