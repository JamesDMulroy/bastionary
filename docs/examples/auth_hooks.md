from auth_hooks import Auth, UserError

# Create a new Auth instance with a key and a custom user class
class User:
    def __init__(self, username, email):
        self.username = username
        self.email = email

auth = auth_hooks.Auth('my_secret_key', User)

# Authenticate a user with custom data
try:
    user = auth.authenticate('username', 'password', {'username': 'john', 'email': 'john@example.com'})
    print(user.username, user.email)
except auth_hooks.UserError as e:
    print(e)
