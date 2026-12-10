import pytest

def test_entropy_strength_score():
    from app import commands, utils

    def score(password):
        return commands.password_strength(password)

    password = "strong_password123!"
    assert score(password) == 100

    password = "weak_password"
    assert score(password) == 0

    password = "short_password"
    with pytest.raises(commands.PasswordException):
        score(password)
