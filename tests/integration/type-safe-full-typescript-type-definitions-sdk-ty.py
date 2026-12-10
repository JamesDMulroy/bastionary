# -*- coding: utf8 -*-
import pytest
import os
import sys
import json
import subprocess

def run_bastion(args):
    return subprocess.run(args, capture_output=True, text=True, check=True)

def test_typesafe():
    output = run_bastion(['sdk/types.py'])

def test_typesafe_failure():
    output = run_bastion(['sdk/fail/types.py'])

    assert output.returncode == 1
