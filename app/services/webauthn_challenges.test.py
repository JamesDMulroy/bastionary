from webauthn_challenges import authn_challenge

def test_authn_challenge_happy():
    challenge = authn_challenges.create_challenge(1)
    assert challenge.version == 1

def test_authn_challenge_edge_1():
    challenge = authn_challenges.create_challenge(-1)
    assert challenge.version == 0

def test_authn_challenge_edge_2():
    with pytest.raises(authn_challenges.ChallengeError):
        challenge = authn_challenges.create_challenge(2)
        assert challenge.version == 2
