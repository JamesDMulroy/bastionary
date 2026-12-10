import pytest

from app import models, utils

@pytest.mark.parametrize("page_size", [1, 10, 20])
def test_paginator_users_list(page_size):
    users = []
    for i in range(1, page_size + 1):
        users.append(models.User(name=f"user_{i}", email=f"user{i}@example.com"))
    for page in utils.paginate(users, page_size):
        assert page != [] and len(page) == page_size

def test_paginator_users_list_empty_list():
    assert utils.paginate([], 10) == []
