# -*- coding: utf-8 -*-

import pytest
import sys
import logging
import os
import tempfile
import io
from app.alembic_chains import AlembicChains

def test_stdout():
    logger = logging.getLogger('test_stdout')
    logger.setLevel(logging.DEBUG)
    hdlr = logging.FileHandler(sys.stdout)
    logger.addHandler(hdlr)
    with tempfile.TemporaryDirectory():
        with tempfile.NamedTemporaryFile(mode='w') as f:
            logger.handlers = [logging.StreamHandler(f)]
            with capture_stdout_stderr() as (stdout, stderr):
                logger.error('Test error')
                assert os.path.exists(f.name)
                assert os.path.getsize(f.name) == 2
            captured = f.read()
            assert captured == """Error\n"""

def test_stdout_overflow():
    logger = logging.getLogger('test_stdout')
    logger.setLevel(logging.DEBUG)
    hdlr = logging.FileHandler(sys.stdout)
    logger.addHandler(hdlr)
    with tempfile.TemporaryDirectory():
        with tempfile.NamedTemporaryFile(mode='w') as f:
            logger.handlers = [logging.StreamHandler(f)]
            with capture_stdout_stderr(capacity=500) as (stdout, stderr):
                f.write('A' * 200)
                logger.error('Test error')
                assert os.path.exists(f.name)
                assert os.path.getsize(f.name) > 200
            captured = f.read()
            assert captured == b'A' * 200 + b'Error\n'

def capture_stdout_stderr(capacity=50):
    import io
    stream = io.IOBase.__init__()
    stream.capacity = capacity
    stream.write = stream.write
    stream.getvalue = stream.getvalue
    stream.flush = stream.flush
    return stream
