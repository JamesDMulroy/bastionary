import pytest

def test_delete_user_happy_path(db: 'BastionaryDB'):
    # given: valid user to delete
    user = db.create_user('username', 'email')

    # when: delete user
    response = db.delete_user('username')
    assert response == 'ok'

    # then: user is gone
    assert db.get_user('username') is None

def test_delete_non_existent_user(db: 'BastionaryDB'):
    # given: non-existent user
    assert db.get_user('non_existent_user') is None

    # when: try delete non-existent user
    response = db.delete_user('non_existent_user')

    # then: return an error
    assert response == 'error: user not found'
