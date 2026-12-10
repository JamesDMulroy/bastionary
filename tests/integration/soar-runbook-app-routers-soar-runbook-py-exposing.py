import pytest

from app.routers import soar_runbook

@pytest.mark.parametrize("status, expected", [
    ("running", {"status": "running", "message": "success", "timestamp": "2022-01-01 12:00:00"}),
    ("failed", {"status": "failed", "message": "error", "timestamp": "2022-01-01 12:00:00"}),
])
def test_get_soar_runbook_status(status, expected):
    response = {"status": status, "message": "success", "timestamp": "2022-01-01 12:00:00"}
    assert soar_runbook.get_soar_runbook_status() == (200, response)

def test_get_soar_runbook_status_not_found():
    response = {"status": "not found"}
    with pytest.raises(Exception):
        soar_runbook.get_soar_runbook_status()
