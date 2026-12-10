#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import List, Tuple

from bastion.bastionary import organization_sso

def test_organization_sso_happy():
    assert organization_sso('test_org') == 'test_org'
    assert organization_sso('non_existent_org') == 'non_existent_org'

def test_organization_sso_empty_string():
    assert organization_sso('') == ''

def test_organization_sso_none():
    assert organization_sso(None) is None
