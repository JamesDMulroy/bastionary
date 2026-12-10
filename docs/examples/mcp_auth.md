from mcp_auth import AuthClient, authenticate

# Create a custom authentication client with token expiration and refresh token management
client = AuthClient('https://example.com/auth-server',
                   auth_type='token',
                   token_lifetime=3600,  # seconds
                   refresh_token='my_refresh_token')

# Authenticate user with custom token
user_info = authenticate('user@example.com', 'password123', token=client.get_token())

# Use the authenticated client to make API requests
response = client.get('https://example.com/api/endpoint', headers={'Authorization': user_info['token']})
print(response.status_code)
