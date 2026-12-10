# -*- coding: utf8 -*-
import pytest
from app import make_app

def test_admin_dashboard_success(make_app):
    from your_module import db
    app = make_app()
    from your_module import get_session
    session = get_session()
    response = app.get('/admin').json
    assert response == {"message": "Hello, World!"}
    assert response["users"] == ["admin", "user1", "user2"]
    assert response["licenses"] == [{"id": 1, "name": "Free License"}, {"id": 2, "name": "Paid License"}]
    assert response["audit_log"] == {"logs": ["log1", "log2", "log3"]}

def test_admin_dashboard_failure(make_app):
    from your_module import db
    app = make_app()
    from your_module import get_session
    session = get_session()
    response = app.get('/admin')
    assert response.status_code == 401
    assert response.json == {"error": "Unauthorized"}
