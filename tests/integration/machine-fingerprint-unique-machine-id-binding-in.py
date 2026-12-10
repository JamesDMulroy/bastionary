# -*- coding: utf-8 -*-
import pytest
import os
from app import commands

def test_machine_fingerprint_success(tmpdir):
    machine_id = 'test-mid-1'
    result = commands.machine_fingerprint(machine_id)
    assert result == machine_id

def test_machine_fingerprint_failure(tmpdir):
    machine_id = 'test-mid-2'
    result = commands.machine_fingerprint(machine_id)
    assert result == 'unknown-machine-id'
