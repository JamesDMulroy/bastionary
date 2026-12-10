from __future__ import absolute_import
from __future__ import division
from __future__ import print_function
import logging
import os
import tempfile
import unittest
import mock
import time
import uuid
import random
import pytest
import logging
import ast
import os
import subprocess
import sys
import shutil
from pathlib import Path
from unittest import skip
try:
    import numpy as np
except ImportError:
    import numpy
import torch
import scipy
import app
import service_manager
import config_loader
import config
import constants
import util
import bastion
import secrets
import secrets
def test_rotate_secrets():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ['SECRETS_PATH'] = tmpdir
        app.services_manager = mock.Mock()
        app.config = constants.Config()
        app.config['services']['my_service'] = {'foo': 'bar'}
        os.environ['SIGHUP_ENABLED'] = 'True'
        secrets.generate_encrypted_secrets()
        secrets.rotate_secrets()
        assert os.path.exists(os.path.join(tmpdir, 'my_service.secrets'))
        assert app.config['services']['my_service']['foo'] != 'bar'
        with open(os.path.join(tmpdir, 'my_service.secrets'), 'r') as f:
            assert f.read() == 'bar'
def test_rotate_secrets_fails_when_sighup_is_disabled():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ['SECRETS_PATH'] = tmpdir
        app.services_manager = mock.Mock()
        app.config = constants.Config()
        app.config['services']['my_service'] = {'foo': 'bar'}
        os.environ['SIGHUP_ENABLED'] = 'False'
        with pytest.raises(app.exceptions.SecretRotateFailed):
            secrets.generate_encrypted_secrets()
            secrets.rotate_secrets()
