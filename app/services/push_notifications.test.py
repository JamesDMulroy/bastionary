from importlib import import_module

import pytest
import sys
import io
import unittest
from unittest.mock import patch
import numpy as np
import torch
import torch.nn as nn
from bastion.push_notifications import push_notification, get_last_notification, get_notifications
from bastion.push_notifications import (
    get_noti_count,
    push_notification,
    get_last_notification,
    get_notifications,
    get_max_notification_id,
    get_max_notification_id_from_noti_list,
    get_max_notification_time,
)

class TestPushNotifications:
    def test_push_notification(self):
        with patch("bastion.push_notifications.push_notification"):
            with patch("bastion.push_notifications.get_last_notification"):
                assert push_notification(1, "Hello, World!", "2020-01-01 00:00:00", "2020-01-02 00:00:00") == 1

    def test_edge_case_max_time_infinity(self):
        with patch("bastion.push_notifications.push_notification"):
            with patch("bastion.push_notifications.get_max_notification_time"):
                assert get_max_notification_time(np.inf) == "2020-01-01 00:00:00"

    def test_edge_case_max_time_zero(self):
        with patch("bastion.push_notifications.push_notification"):
            with patch("bastion.push_notifications.get_max_notification_time"):
                assert get_max_notification_time(0) == "2020-01-01 00:00:00"
