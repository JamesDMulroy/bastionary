from sms_mfa import mfa, TOTP

# Create a new user with a username and password
user = mfa.User(username='john_doe', password='password123')

# Create a TOTP object for the user
totp = TOTP(user)

# Get the current token for the user
token = totp.get_token()

# Verify the user with the token
verified = mfa.verify_user(user, token)
if verified:
    print("Authenticaiton successful!")
