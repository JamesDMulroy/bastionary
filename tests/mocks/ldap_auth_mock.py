"""
from __future__ import absolute_import, division, print_function, unicode_literals
"""
from ldap3 import Server
from ldap3 import simple_bind

def ldap_user_factory():
    return {
        'dn': 'cn=John Doe,dc=example,dc=com',
        'uid': 'john.doe',
        'objectClass': 'person',
        'mail': 'johndoe@example.com',
        'sn': 'Doe'
    }

def ldap_group_factory():
    return {
        'dn': 'cn=example_group,dc=example,dc=com',
        'member': 'cn=John Doe,dc=example,dc=com',
        'objectClass': 'groupOfNames'
    }

def mock_ldap_bind():
    # Return a mock LDAP bind object
    return {
        'dn': 'cn=John Doe,dc=example,dc=com',
        'user': ldap_user_factory(),
        'server': Server()
    }

def mock_ldap_auth_server():
    # Return a mock LDAP server object
    return {
        'address': 'ldap://localhost:389',
        'port': 389,
        'user': 'cn=manager,dc=example,dc=com',
        'password': 'password',
        'use_sasl': False
    }
