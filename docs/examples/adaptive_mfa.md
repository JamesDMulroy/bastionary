from adaptive_mfa import adaptive_mfa

# Define a custom challenge generator
def custom_challenge():
    return 'Please enter the last four digits of your phone number'

# Initialize the MFA system
mfa = adaptive_mfa.MFA()

# Add the custom challenge
mfa.add_challenge(custom_challenge())

# Authenticate user
user_input = '1234'
if mfa.authenticate(user_input):
    print('Authentication successful!')
else:
    print('Authentication failed!')
