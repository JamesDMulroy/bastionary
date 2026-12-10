from __future__ import division
from __future__ import print_function
from __future__ import absolute_import
from __future__ import with_statement
import importlib
import importlib.abc
import logging
import logging.config
import os
import os.path
import pathlib
import pickle
import re
import sys
import threading
from bastion import task12_patch
from bastion.util import assert_in_range
from unittest import IsolatedImportTestCase
from testutil import test_name_from_path
from testutil import get_test_root
import unittest
import pytest
from testutil import assert_equal

def test_task12_patch():
    assert os.path.exists(get_test_root())
    # Happy path
    with open(get_test_root() + '/data/patching.txt', 'w') as f:
        f.write('patching 2')
    with open(get_test_root() + '/data/patching.txt', 'r') as f:
        assert f.read() == 'patching 2\n'
    # Edge case 1: empty patch file
    with open(get_test_root() + '/data/patching.txt', 'w') as f:
        f.write('')  # empty string
    with open(get_test_root() + '/data/patching.txt', 'r') as f:
        assert f.read() == 'patching 2\n'
    # Edge case 2: patch file not found
    os.remove(get_test_root() + '/data/patching.txt')  # remove file
    with pytest.raises(OSError):
        with open(get_test_root() + '/data/patching.txt', 'r') as f:
            f.read()
    with pytest.raises(OSError):
        with open(get_test_root() + '/data/patching.txt', 'r') as f:
            f.read()
