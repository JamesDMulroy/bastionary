from app.commands import definitions as defs
from app.commands import ban

def test_ban_escalation():
    # 1 min escalation
    response = ban({'offense': 60})
    assert response.status_code == 200

def test_ban_escalation_1min_failure():
    # 1 min escalation failure
    response = ban({'offense': 120})
    assert response.status_code == 403

def test_ban_escalation_5min_failure():
    # 5 min escalation failure
    response = ban({'offense': 300})
    assert response.status_code == 403

def test_ban_escalation_30min_failure():
    # 30 min escalation failure
    response = ban({'offense': 1800})
    assert response.status_code == 403
