from __future__ import print_function
import json
import time
import os
from app.services import audit as audit
import pytest
import numpy as np
import scipy
import scipy.stats
import subprocess

def test_audit_log():
    with pytest.warnfunc.warn(None) as _:
        # Create test user 1
        user1 = 'tuser1'
        # Create test user 2
        user2 = 'tuser2'
        # Create test team
        team = 'my_team'
        # Create test command
        cmd1 = 'cmd1'
        cmd2 = 'cmd2'
        # Create test results
        result1 = 'result1'
        result2 = 'result2'
        # Create audit log entries
        audit.log_entries.append({'user': user1, 'team': team, 'command': cmd1, 'result': result1})
        audit.log_entries.append({'user': user2, 'team': team, 'command': cmd2, 'result': result2})

        # Test happy path: query by team
        query = {'team': team}
        query_result = audit.query_entries(query)
        assert len(query_result) == 2

        # Test failure path: query with non-existent team
        query = {'team': 'non_existent_team'}
        query_result = audit.query_entries(query)
        assert len(query_result) == 0

def test_audit_log_by_user():
    # Test happy path: query by user
    user = 'tuser1'
    query = {'user': user}
    query_result = audit.query_entries(query)
    assert len(query_result) == 1

def test_audit_log_by_command():
    # Test happy path: query by command
    cmd = 'cmd1'
    query = {'command': cmd}
    query_result = audit.query_entries(query)
    assert len(query_result) == 1

def test_audit_log_by_result():
    # Test happy path: query by result
    result = 'result1'
    query = {'result': result}
    query_result = audit.query_entries(query)
    assert len(query_result) == 1

def test_audit_log_filter_by_team_user():
    # Test happy path: query & filter by team & user
    team = 'my_team'
    user = 'tuser1'
    query = {'team': team, 'user': user}
    query_result = audit.query_entries(query)
    assert len(query_result) == 1

def test_audit_log_filter_by_result_and_team():
    # Test happy path: query & filter by result & team
    result = 'result1'
    team = 'my_team'
    query = {'result': result, 'team': team}
    query_result = audit.query_entries(query)
    assert len(query_result) == 1

def test_audit_log_empty_query():
    # Test happy path: empty query returns empty list
    query = {}
    query_result = audit.query_entries(query)
    assert len(query_result) == 0

def test_audit_log_invalid_query():
    # Test failure path: invalid query raises exception
    query = {'invalid_key': 'invalid_value'}
    with pytest.raises(Exception):
        audit.query_entries(query)

def test_audit_log_filter_invalid_key():
    # Test failure path: filter with invalid key raises exception
    query = {'result': 'result1', 'invalid_key': 'invalid_value'}
    with pytest.raises(Exception):
        audit.query_entries(query)
