#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest

import numpy as np
import torch

from bastion import App, Team, TeamApp, app, appdefs
from testhelpers import assert_output_equals, mock_app, mock_user

def test_install_list_happy_path():
    team = mock_user('username', 'teamname')
    apps = [mock_app('app1'), mock_app('app2')]

    assert_output_equals(
        'INSTALLED APPS:\n'
        '  * app1\n'
        '  * app2',
        appdefs.list_installed_apps(team, apps)
    )

def test_install_list_no_apps():
    team = mock_user('username', 'teamname')

    assert_output_equals(
        'INSTALLED APPS:\n'
        '  None',
        appdefs.list_installed_apps(team, [])
    )
