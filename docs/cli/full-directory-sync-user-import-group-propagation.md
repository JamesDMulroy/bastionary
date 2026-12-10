from ldap3 import server
from ldap3 import auth
from ldap3 import core

class LDAPAuth:
    def __init__(self, server, user, password):
        self.server = server
        self.user = user
        self.password = password

    def authenticate(self, username, password):
        # Hardcoded for this example
        if username == 'john' and password == 'johndoe':
            return True
        return False
