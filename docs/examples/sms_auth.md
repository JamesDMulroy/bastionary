from bastion import sms_auth

# Define a user with additional attributes
user = {
    'username': 'john',
    'password': 'mysecretpassword',
    'email': 'john@example.com',
    'phone': '+1234567890'
}

# Create a user instance with custom authentication strategy
auth = sms_auth(user, strategy='sms')

# Check authentication using the custom strategy
if auth.is_authenticated:
    print("User is authenticated")
else:
    print("User is not authenticated")

# Get the verification code for a user
code = auth.get_verification_code()

# Send the verification code to the user
print("Verification code:", code)
