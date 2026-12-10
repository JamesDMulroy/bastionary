# tests/test_bastionary.py
import pytest
import time
import os
import subprocess
from subprocess import Popen
from tempfile import NamedTemporaryFile
from astunpy import Bastionary

def test_bastionary_running():
    with NamedTemporaryFile() as f:
        p = Popen(
            f"bastionary -status -format json -out {f.name}",
            shell=True
        )
        output = f.read()
        assert output == """{"status":"running","pid":12345,"last_health_check":"2022-01-01 12:00:00"}"""
        p.terminate()

def test_bastionary_stopped():
    with NamedTemporaryFile() as f:
        p = Popen(
            f"bastionary stop",
            shell=True
        )
        p.communicate()
        output = f.read()
        assert output == """
            {\"status\":\"stopped\",\"pid\":0,\"last_health_check\":\"2022-01-01 12:00:00\"}
        """
        p.terminate()
