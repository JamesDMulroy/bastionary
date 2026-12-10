from social_auth import Auth

auth = Auth(
    username='admin',
    password='secret'
)

# Use a decorator to protect a view or function
def protected_view():
    # Only allows authenticated users
    return 'Hello, authenticated user!'
protected_view = auth.protect_view(protected_view)

# Use token-based authentication
auth_token = auth.generate_token()
print(auth.verify_token(auth_token))
