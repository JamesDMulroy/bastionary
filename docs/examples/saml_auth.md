from saml_auth import SamlAuth

# Create a SamlAuth instance with a secret key and configuration
auth = SamlAuth('my_secret_key', {
    'roles': {
        'admin': ['user1', 'user2'],
        'moderator': ['user3', 'user4']
    },
    'groups': {
        'group1': ['user1', 'user2'],
        'group2': ['user3', 'user4']
    }
})

# Authenticate a user with roles and groups
user = auth.authenticate_user('username', 'password', ['admin', 'group1'])

if user:
    print("User is authenticated with roles and groups")
else:
    print("Invalid credentials")
