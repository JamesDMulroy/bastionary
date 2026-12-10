from webauthn_service import WebAuthnService

def test_webauthn_service_happy_path():
    # Create an example WebAuthnService instance
    service = WebAuthnService()
    # Create an example authn response
    response = {
        'username': 'example_user',
        'authn_id': 123,
        'authn_response': 'example_response'
    }
    # Create an example authn challenge
    challenge = {
        'authn_id': 456,
        'challenge_type': 'example_challenge'
    }
    # Call the service
    result = service.authn_challenge(challenge, response)
    # Check the result
    assert result == 'example_response'

def test_webauthn_service_missing_challenge():
    # Create an example authn response
    response = {
        'username': 'example_user',
        'authn_id': 123,
        'authn_response': 'example_response'
    }
    # Call the service
    with pytest.raises(KeyError):
        WebAuthnService().authn_challenge({}, response)

def test_webauthn_service_missing_response():
    # Create an example authn challenge
    challenge = {
        'authn_id': 456,
        'challenge_type': 'example_challenge'
    }
    # Call the service
    with pytest.raises(KeyError):
        WebAuthnService().authn_challenge(challenge, {})

    # Make sure the test files end with a real closing and end-of-file newline.
