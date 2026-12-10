# -*- coding: utf-8

import os
import shutil
import subprocess
import pytest
import json
import requests
import tempfile
import pathlib
import random

from scripts.seed_demo_tenant import seed

def test_seed_demo_tenant(tmp_path):
    # Create a temporary directory for the test
    temp_dir = str(tmp_path / 'demo_tenant')
    os.mkdir(temp_dir)

    # Run the script
    with tempfile.NamedTemporaryFile(mode='w') as f:
        with open('tests/integration/inputs/seed_demo_tenant.json', 'r') as input_file:
            f.write(json.dumps({
                'temp_dir': temp_dir,
                'seed_users': 4,
                'seed_teams': 2,
                'seed_orgs': 1,
                'seed_apps': 1,
                'seed_installs': 2,
                'seed_licenses': 5,
                'seed_audits': 10,
                'seed_webhook': True,
                'seedenterprise_connection': 'mocked'
            }))
        result = subprocess.run(['python', 'scripts/seed_demo_tenant.py', 'tests/integration/inputs/seed_demo_tenant.json'])

    # Assert happy path: the script exits successfully
    assert result.returncode == 0

    # Assert failure path: the script crashes when the temp dir is non-empty
    def test_seed_demo_tenant_empty_temp_dir():
        # Make temp dir empty, run script, and assert crash
        os.rmtree(temp_dir)
        os.mkdir(temp_dir)
        with tempfile.NamedTemporaryFile(mode='w') as f:
            with open('tests/integration/inputs/seed_demo_tenant.json', 'r') as input_file:
                f.write(json.dumps({
                    'temp_dir': temp_dir,
                    'seed_users': 4,
                    'seed_teams': 2,
                    'seed_orgs': 1,
                    'seed_apps': 1,
                    'seed_installs': 2,
                    'seed_licenses': 5,
                    'seed_audits': 10,
                    'seed_webhook': True,
                    'seedenterprise_connection': 'mocked'
                }))
        result = subprocess.run(['python', 'scripts/seed_demo_tenant.py', 'tests/integration/inputs/seed_demo_tenant.json'])
        assert result.returncode != 0
