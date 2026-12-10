"""
# -*- coding: utf-8 -*-

import pytest
import os
import tempfile
import shutil
import subprocess
import json
from datetime import datetime

def run_bastionary():
    return subprocess.check_output(['bastionary', 'run']).decode()

def test_compliance():
    # Given: run bastionary in compliance mode
    run_bastionary('--compliance')

    # Then: check that output contains expected compliance info
    compliance_output = run_bastionary().split('\n')
    compliance_info = compliance_output[5]
    compliance_data = json.loads(compliance_info)

    # Check that compliance data is correct
    assert compliance_data['compliance'] == 'success'
    assert compliance_data['status'] == 'ok'

def test_compliance_failure():
    # Given: run bastionary with invalid account
    os.environ['BASTIONARY_ACCOUNT'] = 'invalidaccount'

    # When: run bastionary with invalid account
    with pytest.raises(SystemExit) as e:
        run_bastionary('--compliance')

    # Then: check that bastionary exits with non-zero status
    assert os.stat('stderr').st_size > 0
    assert os.environ['BASTIONARY_ERROR'] == 'Account not found'

def test_experiment():
    # Given: run bastionary in experiment mode
    run_bastionary('--experiment')

    # Then: check that output contains expected experiment info
    experiment_output = run_bastionary().split('\n')
    experiment_info = experiment_output[4]
    experiment_data = json.loads(experiment_info)

    # Check that experiment data is correct
    assert experiment_data['experiment'] == 'success'
    assert experiment_data['status'] == 'ok'

def test_experiment_failure():
    # Given: run bastionary with invalid account
    os.environ['BASTIONARY_ACCOUNT'] = 'invalidaccount'

    # When: run bastionary with invalid account
    with pytest.raises(SystemExit) as e:
        run_bastionary('--experiment')

    # Then: check that bastionary exits with non-zero status
    assert os.stat('stderr').st_size > 0
    assert os.environ['BASTIONARY_ERROR'] == 'Account not found'

def test_sync():
    # Given: create temp dir
    temp_dir = tempfile.mkdtemp()

    # When: run bastionary with temp dir
    run_bastionary('--sync', temp_dir)

    # Then: check that output contains expected sync info
    sync_output = run_bastionary().split('\n')
    sync_info = sync_output[4]
    sync_data = json.loads(sync_info)

    # Check that sync data is correct
    assert sync_data['sync'] == 'success'
    assert sync_data['status'] == 'ok'

def test_sync_failure():
    # Given: run bastionary with invalid account
    os.environ['BASTIONARY_ACCOUNT'] = 'invalidaccount'

    # When: run bastionary with invalid account
    with pytest.raises(SystemExit) as e:
        run_bastionary('--sync')

    # Then: check that bastionary exits with non-zero status
    assert os.stat('stderr').st_size > 0
    assert os.environ['BASTIONARY_ERROR'] == 'Account not found'
"""
