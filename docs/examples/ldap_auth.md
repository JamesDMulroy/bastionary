import ldap_auth

# Set up LDAP connection details
ldap_server = "localhost"
ldap_port = 389
ldap_basedn = "dc=example,dc=com"
ldap_username = "cn=manager,dc=example,dc=com"
ldap_password = "password"

# Initialize LDAP connection
ldap_auth.init_connection(ldap_server, ldap_port, ldap_basedn, ldap_username, ldap_password)

# Authenticate user with user ID, email, and password
user_id = "12345"
email = "jane.doe@example.com"
is_authenticated = ldap_auth.peterson(username, user_id, email, password)

print(is_authenticated)  # Output: True
