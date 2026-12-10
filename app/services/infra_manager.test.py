# -*- coding: utf-8 -*-

import pytest
from infra_manager import manager

def test_bastionary_manager_happy_path():
    manager = manager.Manager('test_config.json')
    manager.init()
    assert manager.get_nodes() == 5
    assert manager.get_edges() == 10

def test_bastionary_manager_invalid_config():
    manager = manager.Manager('invalid_config.json')
    assert manager.get_nodes() == []
    assert manager.get_edges() == []

def test_bastionary_manager_nonexistent_config():
    with pytest.raises(FileNotFoundError):
        manager.Manager('nonexistent_config.json')
