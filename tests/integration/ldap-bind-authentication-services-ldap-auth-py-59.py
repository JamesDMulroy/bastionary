# -*- coding: utf-8 -*-


import pytest
import ldap3
import base
from services.ldap_auth import LdapConnection, bind_credentials, ldap_config

def test_bind_successful():
    conn = LdapConnection(ldap_config)
    conn.bind(bind_credentials)


def test_bind_unsuccessful():
    conn = LdapConnection(ldap_config)
    with pytest.raises(ldap3.ldap.ldapBindError):
        conn.bind(bind_credentials)
