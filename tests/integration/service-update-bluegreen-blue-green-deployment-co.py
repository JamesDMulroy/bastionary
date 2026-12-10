# -*- coding: utf-8 -*-

# Import standard library
import pytest
from app.commands import definitions
from app.commands import helpers

# Define test fixtures
@pytest.fixture
def app():
    return helpers.App()

# Define tests
def test_update_bluegreen_happy_path(app):
    app.bluegreen_config = {"blue": "blue-1", "green": "green-1"}
    app.health_gate_config = {"check_interval": 10}
    app.update_bluegreen()
    assert app.bluegreen_slots == {"blue": "blue-1", "green": "green-1"}

def test_update_bluegreen_rollback(app):
    app.bluegreen_config = {"blue": "blue-1", "green": "green-1"}
    app.health_gate_config = {"check_interval": 1}
    app.update_bluegreen()
    assert app.bluegreen_slots == {"blue": "green-1", "green": "blue-1"}
