from typing import Dict, Any

def session_alerts_fixture() -> Dict[str, Any]:
    alerts = [
        {"timestamp": "2020-01-01 00:00:00", "type": "INFO", "message": "User logged in"},
        {"timestamp": "2020-01-02 00:00:00", "type": "WARNING", "message": "Database connection timed out"},
        {"timestamp": "2020-01-03 00:00:00", "type": "CRITICAL", "message": "System crashed"}
    ]
    return alerts

def session_alerts_data_fixture() -> Dict[str, Any]:
    return {
        "session_id": 1,
        "username": "testuser",
        "ip_address": "192.0.2.1",
        "alerts": session_alerts_fixture()
    }
