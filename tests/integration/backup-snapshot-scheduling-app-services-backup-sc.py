# -*- coding: utf-8 -*-

import os
import re
import pytest
import json
import datetime
import subprocess
import shlex
import boto3
import logging
import sqlite3
import requests

from datetime import timedelta
from typing import List, Dict, Any

def test_backup_scheduler_success(tmpdir):
    os.environ['HETZNER_S3_BUCKET'] = 'backup-bucket'
    os.environ['HETZNER_S3_ACCESS_KEY'] = 'hetzner-key'
    os.environ['HETZNER_S3_SECRET_KEY'] = 'hetzner-secret'
    os.environ['HETZNER_S3_ENDPOINT'] = 'https://s3.hetzner.ru'

    # mock config
    config = {
        'database': 'sqlite3://:memory:',
        'backup_interval': 30,
        'backup_keep_days': 7,
        'backup_keep_weeks': 4,
        'backup_keep_months': 1
    }

    # run backup scheduler
    subprocess.run(['python', '-m', 'app', 'services', 'backup_scheduler'])

    # check that db is backed up
    assert tmpdir.join('backup.sql').exists()

    # check that last backup timestamp is recent enough
    last_backup_timestamp = datetime.datetime.now() - timedelta(days=2)

    # check that recent backups are kept
    recent_backups = tmpdir.join('backups').glob('*.sql')
    assert len(recent_backups) >= config['backup_keep_days']

    # check that weekly backups are kept
    weekly_backups = tmpdir.join('backups/weekly').glob('*.sql')
    assert len(weekly_backups) >= config['backup_keep_weeks']

    # check that monthly backups are kept
    monthly_backups = tmpdir.join('backups/monthly').glob('*.sql')
    assert len(monthly_backups) >= config['backup_keep_months']

    # check that history endpoint returns correct data
    response = requests.get('http://localhost:8000/backup-scheduler/history')
    assert response.status_code == 200
    assert response.json() == {
        'backups': [
            {
                'timestamp': str(last_backup_timestamp),
                'filename': 'backup.sql'
            }
        ]
    }

    # check that start/stop endpoints are working correctly
    response = requests.get('http://localhost:8000/backup-scheduler/start')
    assert response.status_code == 200
    response = requests.get('http://localhost:8000/backup-scheduler/stop')
    assert response.status_code == 200

    # check that _run_pg_dump is called with correct parameters
    with open(tmpdir.join('app', 'services', 'backup_scheduler.py')) as f:
        code = f.read()
    assert re.search(r'pg_dump --format=custom -U 1 -n 2 -d db_name -f backup.sql', code)

    # check that _upload_to_hetzner is called with correct parameters
    with open(tmpdir.join('app', 'services', 'backup_scheduler.py')) as f:
        code = f.read()
    assert re.search(r'boto3.client\(Hetzner\)', code)
    assert re.search(r'os.environ\["HETZNER_S3_ACCESS_KEY"\] = "hetzner-key"\]', code)
    assert re.search(r'os.environ\["HETZNER_S3_SECRET_KEY"\] = "hetzner-secret"\]', code)
    assert re.search(r'os.environ\["HETZNER_S3_ENDPOINT"\] = "https://s3.hetzner.ru"\]', code)

    # check that _rotate is called with correct parameters
    with open(tmpdir.join('app', 'services', 'backup_scheduler.py')) as f:
        code = f.read()
    assert re.search(r'os.makedirs\(\'backups\/recent\'\)', code)
    assert re.search(r'os.makedirs\(\'backups\/weekly\'\)', code)
    assert re.search(r'os.makedirs\(\'backups\/monthly\'\)', code)

def test_backup_scheduler_failure(tmpdir):
    os.environ['DATABASE'] = 'sqlite3://:memory:'

    # run backup scheduler
    subprocess.run(['python', '-m', 'app', 'services', 'backup_scheduler'])

    # check that error message is returned
    response = requests.get('http://localhost:8000/backup-scheduler/config')
    assert response.status_code == 200
    assert response.json()['status'] == 'skipped'
    assert response.json()['reason'] == 'database type is not supported'

    # check that backup is not run
    assert not tmpdir.join('backup.sql').exists()

    # check that HETZNER_S3_* vars are not defined
    assert 'HETZNER_S3_BUCKET' not in os.environ
    assert 'HETZNER_S3_ACCESS_KEY' not in os.environ
    assert 'HETZNER_S3_SECRET_KEY' not in os.environ
    assert 'HETZNER_S3_ENDPOINT' not in os.environ
