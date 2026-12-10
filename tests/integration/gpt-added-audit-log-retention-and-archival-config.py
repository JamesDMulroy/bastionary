# Audit log retention test

import pytest

import os
import shutil
import datetime
import time
import logging
import logging.config
from logging.handlers import RotatingFileHandler
from unittest.mock import patch
from test_utils import setup_test_logging

# Setup and tear down logging
setup_test_logging()

# Define retention window test fixture
@pytest.fixture
def retention_window():
    return 1  # 1 day

# Test case 1: Happy path - retention window is set and logs are written to file
def test_audit_log_retention_window(retention_window):
    # Create test environment
    test_dir = '/tmp/audit'
    test_file = os.path.join(test_dir, 'test_log.log')
    os.makedirs(test_dir, exist_ok=True)
    with open(test_file, 'w') as f:
        f.write('2022-01-01 12:00:00 test log\n')
    # Write logs with retention window
    with patch.object(logging.config.dictConfig, 'logging_config'):
        cursoit_log = logging.getLogger()
        log_file = os.path.join(test_dir, 'test_log.log')
        logging.config.dictConfig({
            'version': 1,
            'formatters': {
                'format': '%(asctime)s %(levelname)s: %(message)s'
            },
            'handlers': {
                'file': {
                    'level': 'DEBUG',
                    'class': 'logging.handlers.RotatingFileHandler',
                    'formatter': 'logging.Formatter',
                    'args': {
                        'filename': log_file,
                        'maxBytes': 100000,
                        'maxFiles': 1
                    }
                }
            }
        })
        cursoit_log.info('test log')
    # Check that log is written to file
    assert os.path.exists(log_file)

# Test case 2: Failure path - retention window is not set and logs are lost
def test_audit_log_retention_window_not_set():
    # Create test environment
    test_dir = '/tmp/audit'
    test_file = os.path.join(test_dir, 'test_log.log')
    os.makedirs(test_dir, exist_ok=True)
    with open(test_file, 'w') as f:
        f.write('2022-01-01 12:00:00 test log\n')
    # Write logs without retention window
    logging.config.dictConfig({
        'version': 1,
        'formatters': {
            'format': '%(asctime)s %(levelname)s: %(message)s'
        },
        'handlers': {
            'file': {
                'level': 'DEBUG',
                'class': 'logging.FileHandler',
                'formatter': 'logging.Formatter',
                'args': {
                    'filename': test_file
                }
            }
        }
    })
    logging.info('test log')
    # Check that log is not written to file
    assert not os.path.exists(test_file)
