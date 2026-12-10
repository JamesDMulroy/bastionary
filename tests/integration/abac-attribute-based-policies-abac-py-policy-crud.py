from app import services, definitions

def test_abac_crud(policies_db):
    policy = policies_db.create("admin")
    policy2 = policies_db.create("guest")
    policy3 = policies_db.create("test1", "test2")

    assert policy.id == 1
    assert policy2.id == 2
    assert policy3.id == 3

    policy = services.AccessPolicy.find("1")
    assert policy.name == "admin"
    assert policy.rules == []

    policy.rules = ["test1"]
    services.AccessPolicy.find("1").rules = ["test2"]
    services.AccessPolicy.update("1", "test1")
    services.AccessPolicy.update("1", "test2")

    policy = services.AccessPolicy.find("1")
    assert policy.rules == ["test1", "test2"]

    services.AccessPolicy.delete("1")
    assert services.AccessPolicy.find("1") is None

def test_evaluate_access_with_ip_and_time_and_role_and_auth_level():
    services.AccessPolicy.create("admin", ["test1", "test2"])
    services.AccessPolicy.create("guest", ["test2"])
    services.AccessPolicy.create("test", ["test1"])

    result = services.evaluate_access("1", "192.168.0.1", "2022-01-01 12:00:00", "test1", "test1")
    assert result is None

    result = services.evaluate_access("1", "192.168.0.1", "2022-01-01 13:00:00", "test1", "test1")
    assert result == 0

    result = services.evaluate_access("2", "192.168.0.1", "2022-01-01 13:00:00", "test1", "test1")
    assert result is None

    result = services.evaluate_access("1", "192.168.0.1", "2022-01-01 13:00:00", "test2", "test1")
    assert result == 0

    result = services.evaluate_access("1", "192.168.0.1", "2022-01-01 13:00:00", "test2", "test2")
    assert result == 0
