from webauthn_challenges import WebAuthNChallenge

# Create a new WebAuthN challenge object
challenge = WebAuthNChallenge(
    user_id='username',
    username='username',
    authenticator_id='authenticator-id',
    authenticator_data='{"challenge_type": "public_key"}',
    assertion=None,
    response=None
)

# Set the assertion from the user
assertion = challenge.assertion()

# Set the response from the user
response = challenge.response()

# Use the assertion and response to verify the user
verified = challenge.verify.assertion(assertion, response)

if verified:
    print("User authenticated successfully!")
else:
    print("Authentication failed!")
