import pytest

from app.services.access_control import access_control

def test_ip_auto_ban_happy_path():
    ip = '192.0.0.1'
    attempts = 5
    ban_duration_minutes = 1
    assert access_control.ip_auto_ban(ip, attempts, ban_duration_minutes) == True

def test_ip_auto_ban_failure_path():
    ip = '192.0.0.1'
    attempts = 4
    ban_duration_minutes = 1
    assert access_control.ip_auto_ban(ip, attempts, ban_duration_minutes) == False
