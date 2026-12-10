import pytest
from app import models, commands, utils

def test_list_active_sessions(happy_path_db):
    result = commands.list_active_sessions()
    assert result['status'] == 'ok'
    assert result['data']['sessions'] == [
        {'id': 1, 'name': 'session1', 'user_id': 1, 'created_at': '2022-01-01 12:00:00', 'updated_at': '2022-01-01 12:00:00'},
        {'id': 2, 'name': 'session2', 'user_id': 1, 'created_at': '2022-01-01 12:00:00', 'updated_at': '2022-01-01 12:00:00'},
    ]
    assert result['meta']['pagination']['total'] == 2
    assert result['meta']['pagination']['page'] == 1
    assert result['meta']['pagination']['per_page'] == 2

def test_list_active_sessions_empty_list(failure_path_db):
    result = commands.list_active_sessions()
    assert result['status'] == 'ok'
    assert result['data']['sessions'] == []
    assert result['meta']['pagination']['total'] == 0
    assert result['meta']['pagination']['page'] == 1
    assert result['meta']['pagination']['per_page'] == 2
