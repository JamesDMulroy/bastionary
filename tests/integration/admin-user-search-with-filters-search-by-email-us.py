# -*- coding: utf-8 -*-

import pytest
from flask import url_for
from unittest.mock import Mock

from app.alembic.versions import v4d2b8f7e9c10

@pytest.mark.parametrize(
    'user_id, username, email, expected_url, status, expected_status_code',
    [
        ('123', 'johnDoe', 'johndoe@example.com', '/admin/users/123/search/johndoe', 200, 200),
        ('456', 'otherUser', 'other@example.com', '/admin/users/123/search/otherUser', 404, 404),
    ]
)
def test_get_user_search_by_email_or_username(
    client, 
    user_id, 
    username, 
    email, 
    expected_url, 
    status, 
    expected_status_code
):
    with client.session_transaction() as sess:
        sess['admin_user'] = user_id

    resp = client.get(f'{expected_url}?search={username or email}')
    assert resp.status_code == expected_status_code

    if status == 200:
        assert resp.json['id'] == user_id

@pytest.mark.parametrize(
    'user_id, username, expected_url, expected_status_code',
    [
        ('123', 'johndoe', '/admin/users/123/search/johndoe', 200),
        ('123', 'otherUser', '/admin/users/123/search/otherUser', 200),
        ('999', 'johndoe', '/admin/users/123/search/johndoe', 404),
        ('', 'johndoe', '/admin/users/123/search/johndoe', 404),
    ]
)
def test_get_user_search_by_email_or_username_filter_by_status(
    client, 
    user_id, 
    username, 
    expected_url, 
    expected_status_code
):
    with client.session_transaction() as sess:
        sess['admin_user'] = user_id
        sess['status_filter'] = {'status': 'active'}

    resp = client.get(f'{expected_url}?search={username}&status=active')
    assert resp.status_code == expected_status_code

@pytest.mark.parametrize(
    'user_id, username, expected_url, expected_status_code, expected_start_date',
    [
        ('123', 'johndoe', '/admin/users/123/search/johndoe', 200, '2022-01-01'),
        ('123', 'otherUser', '/admin/users/123/search/otherUser', 200, '2022-01-01'),
        ('999', 'johndoe', '/admin/users/123/search/johndoe', 404, '2022-01-01'),
        ('', 'johndoe', '/admin/users/123/search/johndoe', 404, '2022-01-01'),
    ]
)
def test_get_user_search_by_email_or_username_filter_by_date(
    client, 
    user_id, 
    username, 
    expected_url, 
    expected_status_code, 
    expected_start_date
):
    with client.session_transaction() as sess:
        sess['admin_user'] = user_id
        sess['start_date_filter'] = expected_start_date

    resp = client.get(f'{expected_url}?search={username}')
    assert resp.status_code == expected_status_code
