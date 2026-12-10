#!/usr/bin/env python
# tests/integration/app_install_config_test.py

import json
import pytest
import os
import shutil
import subprocess

from pathlib import Path

def run_bastionary(cmd):
    process = subprocess.run(cmd, shell=True, check=True)
    return process

def get_config_path():
    return os.path.join(os.path.dirname(__file__), 'config.json')

def test_install_config_success():
    cmd = f"bastionary install --config={get_config_path()}"
    result = run_bastionary(cmd)
    assert result.returncode == 0

def test_install_config_failure():
    cmd = f"bastionary install --config=file+that+does+not+exist.json"
    result = run_bastionary(cmd)
    assert result.returncode != 0
