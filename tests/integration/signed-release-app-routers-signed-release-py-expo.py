# -*- coding: utf-8 -*-
import pytest

from app.routers import signed_release

@pytest.mark.parametrize("test_input, expected", [
    ({'id': '123', 'status': 'ok'}, 0),
    ({'id': 'abc', 'status': 'ko'}, 2),
    ({'id': '456', 'status': None}, 3)
])
def test_signed_release_status(test_input, expected):
    response = signed_release.get_signed_release_status(test_input['id'])
    assert response['status_code'] == expected
    assert response['status'] == test_input['status']
