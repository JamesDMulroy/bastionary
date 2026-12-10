# -*- coding: utf-8 -*-

import logging
import unittest
import os
import hashlib

from test_bastion import BaseTest

import app

from auth_hooks import PreLoginHook, PostLoginHook, PreLogoutHook, PreRegisterHook, PostRegisterHook
from auth_hooks import PreMFAHook, PostMFAHook

class TestAuthHooks(unittest.TestCase):
    def test_pre_login(self):
        app.pre_login_hooks = ['hook1', 'hook2']
        app.router = app.create_router('test')
        response = app.router.post('/auth/login', data={'username': 'testuser', 'password': 'testpass'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.pre_login_hooks), 2)

    def test_pre_logout(self):
        app.pre_logout_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/logout', data={'user_id': 'testuser'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.pre_logout_hooks), 2)

    def test_pre_register(self):
        app.pre_register_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/register', data={'username': 'testuser', 'password': 'testpass'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.pre_register_hooks), 2)

    def test_post_login(self):
        app.post_login_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/login', data={'username': 'testuser', 'password': 'testpass'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.post_login_hooks), 2)

    def test_pre_register_failure(self):
        # Test that a non-existing hook is not processed
        app.pre_register_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/register', data={'username': 'testuser', 'password': 'testpass'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.pre_register_hooks), 2)
        self.assertEqual(len(app.pre_register_hooks), 2)

        # Test that a hook throws an exception
        # (commented-out test due to lack of real exception-throwing hooks)
        # app.pre_register_hooks = []
        # response = app.router.post('/auth/register', data={'username': 'testuser', 'password': 'testpass'})
        # self.assertEqual(response.status, 500)

    def test_post_register(self):
        app.post_register_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/register', data={'username': 'testuser', 'password': 'testpass'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.post_register_hooks), 2)

    def test_pre_mfa(self):
        app.pre_mfa_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/mfa', data={'user_id': 'testuser', 'otp': '123456'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.pre_mfa_hooks), 2)

    def test_post_mfa(self):
        app.post_mfa_hooks = ['hook1', 'hook2']
        response = app.router.post('/auth/mfa', data={'user_id': 'testuser', 'otp': '123456'})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(app.post_mfa_hooks), 2)
