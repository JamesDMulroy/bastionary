# -*- coding: utf-8 -*-

import pytest
from bastion.commands import APP_REGISTER

def test_app_register_success():
    app_id = 'test-app-123'
    app_slug = 'test-app-123'
    redirect_urls = ['/test-url1', '/test-url2']

    result = APP_REGISTER('app_id', app_slug, redirect_urls)
    assert result == {'status': 'ok', 'message': None, 'data': {
        'app_id': app_id,
        'app_slug': app_slug,
        'redirect_urls': redirect_urls,
    }}

def test_app_register_failure():
    app_id = 'test-app-123'
    app_slug = 'test-app-123'
    redirect_urls = ['/test-url1', '/test-url2']

    with pytest.raises(Exception):
        APP_REGISTER('invalid-id', app_slug, redirect_urls)
