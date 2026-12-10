import pytest

import os
import signal
import time
import sys
import unittest
import logging
from contextlib import contextmanager

from bastion import run_bastion

def test_stop_graceful_happy_path():
    # Start Bastion in the background
    p = run_bastion()

    # Send SIGTERM
    os.killpg(p.pid, signal.SIGTERM)

    # Wait for 5 seconds
    time.sleep(5)

    # Check that the process still exists
    assert os.waitpid(p.pid, os.WNO) == p.pid

    # Send SIGKILL
    os.killpg(p.pid, signal.SIGKILL)

    # Wait for process to exit
    os.waitpid(p.pid, os.WNO)

def test_stop_graceful_failure_path():
    # Start Bastion in the background
    p = run_bastion()

    # Send SIGKILL immediately
    os.killpg(p.pid, signal.SIGKILL)

    # Check that the process is gone immediately
    with pytest.raises(FileNotFoundError):
        os.waitpid(p.pid, os.WNO)

    # Clean up
    os.waitpid(p.pid, os.WNO)
