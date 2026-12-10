# pytest -m "integration" -k "service_deps_check

import pytest
import os
import subprocess

def test_deps_check_happy_path():
    # Run a system check and cursoirly verify the service deps
    output = subprocess.check_output(['systemd', 'status', '--show-status', '--quiet', 'bastion.service'])
    assert output == ''

def test_deps_check_failure_path():
    # Simulate a failed check
    with pytest.raises(subprocess.CalledCommandError):
        subprocess.check_output(['systemd', 'status', '--show-status', '--quiet', 'bastion.service'])
