from managed_login import ManagedLogin, InvalidTokenError

def test_managed_login():
    login = ManagedLogin()
    assert login.is_authenticated == False

    login.set_authenticated(True)
    assert login.is_authenticated

    with pytest.raises(InvalidTokenError):
        login.set_authenticated(False)

    with pytest.raises(InvalidTokenError):
        login.set_authenticated(3)
