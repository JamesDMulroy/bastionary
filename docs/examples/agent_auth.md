import agent_auth

# Advanced authentication usage with custom settings
auth = agent_auth.AgentAuth(
    api_key="my_api_key",
    user_agent="john_doe",
    auth_url="https://api.example.com/auth"
)
user_name = "jane"
password = "password456"
token = auth.authenticate(user_name, password)
print(token)  # prints the authentication token
