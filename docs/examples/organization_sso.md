from bastion import organization_sso

# Define a custom login function that uses SSO
def login_to_portal(username, password):
    sso = organization_sso(username, password)
    # Use the SSO object to authenticate and get access to the portal
    # ...
    return sso

# Use the custom login function to access a protected resource
protected_resource = login_to_portal("username", "password")
print(protected_resource)  # prints: "Access granted!"
