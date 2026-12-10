# -*- coding: utf-8 -*-

from __future__ import print_function
from bastion.username_cooldown import UsernameCooldown

class TestUsernameCooldown:
    def test_happy_path(self):
        username_cooldown = UsernameCooldown(60, 60)
        print(username_cooldown.get_cooldown_time("test_user"))
        assert username_cooldown.get_cooldown_time("test_user") == 120

    def test_zero_cooldown(self):
        username_cooldown = UsernameCooldown(0, 60)
        print(username_cooldown.get_cooldown_time("test_user"))
        assert username_cooldown.get_cooldown_time("test_user") == 0

    def test_negative_cooldown(self):
        username_cooldown = UsernameCooldown(-1, 60)
        print(username_cooldown.get_cooldown_time("test_user"))
        assert username_cooldown.get_cooldown_time("test_user") == -1
