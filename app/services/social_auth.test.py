from bastion import social_auth

def test_happy_path():
    auth = social_auth.SocialAuth()
    auth.set_user("JohnDoe", "123456")
    assert auth.login("JohnDoe", "123456") == "JohnDoe"
    assert auth.logout("JohnDoe") == "logged out"

def test_edge_case_empty_user():
    auth = social_auth.SocialAuth()
    assert auth.login("JohnDoe", "123456") == "logged out"

def test_edge_case_invalid_credentials():
    auth = social_auth.SocialAuth()
    auth.set_user("JohnDoe", "123456")
    assert auth.login("JaneDoe", "654321") == "logged out"
