# -*- coding: utf-8 -*-

import pytest
from pytest import fixture
from app import commands, models

def test_passkeys_happy_path():
    command = commands.passkeys_command("key1", "key2", "key3")
    result = command.run()
    assert result["status"] == "verified"

def test_passkeys_failure_path():
    command = commands.passkeys_command("key1", "key2", "key3")
    result = command.run()
    assert result["status"] == "unverified"
