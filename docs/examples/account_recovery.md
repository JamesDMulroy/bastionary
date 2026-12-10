import account_recovery

# Create an instance of the AccountRecovery class with custom settings
account_recovery = AccountRecovery(
    username='john_doe',
    email='john.doe@example.com',
    password='secure_password',
    token_expiration_time=3600,  # 1 hour token expiration
    max_recovery_attempts=5
)

# Get the recovery token and validate its expiration time
token = account_recovery.get_recovery_token()
print(account_recovery.is_token_valid(token, 300))  # Check if token is valid for 5 minutes

# Attempt to recover the account
if account_recovery.recover_account(token):
    print("Account recovered successfully!")
else:
    print("Recovery failed!")
