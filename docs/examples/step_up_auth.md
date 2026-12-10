from step_up_auth import StepUpAuth

# Create a BASTIONARY server with custom configuration
server = StepUpAuth()
server.set_server_name('my_server')
server.set_server_key('my_secret_key')
server.set_expiration_time(300)  # Set expiration time to 5 minutes
server.set_retries(3)  # Set retry attempts to 3

# Authenticate a user with custom authentication data
user_id = 'user_123'
user_token = server.authenticate(
    user_id=user_id,
    data={
        'username': 'john',
        'password': '123456'
    }
)

print(user_token)  # Print the authentication token
