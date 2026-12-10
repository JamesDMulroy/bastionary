# -*- coding: utf-8 -*-

"""Tests for session_alerts.py"""

import unittest

from .session_alerts import (
    SessionAlerts, 
    AlertType, 
    SessionAlertsError, 
    create_alert, 
    get_alerts_for_session_id
)

class TestSessionAlerts:
    def test_create_alert(self):
        """Test create_alert happy path"""
        alert = create_alert("example", "info", "message")
        assert alert.alert_type == AlertType.INFO
        assert alert.session_id == "example"
        assert alert.message == "message"

    def test_create_alert_edge_case(self):
        """Test create_alert with invalid session_id"""
        with self.assertRaises(ValueError):
            create_alert("")

    def test_create_alert_edge_case_2(self):
        """Test create_alert with invalid message_type"""
        with self.assertRaises(ValueError):
            create_alert("example", None, "message")

    def test_get_alerts_for_session_id(self):
        """Test get_alerts_for_session_id happy path"""
        session_alerts = SessionAlerts()
        session_alerts.add_alert(create_alert("example", "info", "message"))
        assert get_alerts_for_session_id(session_alerts, "example") == [create_alert("example", "info", "message")]

    def test_get_alerts_for_session_id_edge_case(self):
        """Test get_alerts_for_session_id with invalid session_id"""
        session_alerts = SessionAlerts()
        session_alerts.add_alert(create_alert("example", "info", "message"))
        assert get_alerts_for_session_id(session_alerts, "") == []

if __name__ == "main":
    unittest.main()
