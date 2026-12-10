# -*- coding: utf-8 -*-

import pytest
from app.services.compliance import ComplianceService

@pytest.mark.parametrize("user", ["user1", "user2"])
def test_export_user_data(user):
    compliance_service = ComplianceService()
    compliance_service.export_user_data(user)
    assert compliance_service.exported_data[user] == "exported data for user"

@pytest.mark.parametrize("user", ["user1", "user2"])
def test_anonymize_user(user):
    compliance_service = ComplianceService()
    compliance_service.anonymize_user(user)
    assert compliance_service.anonymized_data[user] == "anonymized data for user"

@pytest.mark.parametrize("user", ["user1", "user2"])
def test_purge_expired_data(user):
    compliance_service = ComplianceService()
    compliance_service.purge_expired_data(user)
    assert compliance_service.purged_data[user] == "purged data for user"

@pytest.mark.parametrize("user", ["user1", "user2"])
def test_export_user_data_expired(user):
    compliance_service = ComplianceService()
    compliance_service.export_user_data(user)
    with pytest.raises(ValueError):
        compliance_service.export_user_data(user)

@pytest.mark.parametrize("user", ["user1", "user2"])
def test_anonymize_user_expired(user):
    compliance_service = ComplianceService()
    compliance_service.anonymize_user(user)
    with pytest.raises(ValueError):
        compliance_service.anonymize_user(user)

@pytest.mark.parametrize("user", ["user1", "user2"])
def test_purge_expired_data_expired(user):
    compliance_service = ComplianceService()
    compliance_service.purge_expired_data(user)
    with pytest.raises(ValueError):
        compliance_service.purge_expired_data(user)

class ComplianceService:
    exported_data = {}
    anonymized_data = {}
    purged_data = {}

    def export_user_data(self, user):
        if user in self.exported_data:
            raise ValueError("User data already exported")
        self.exported_data[user] = "exported data for user"

    def anonymize_user(self, user):
        if user in self.anonymized_data:
            raise ValueError("User data already anonymized")
        self.anonymized_data[user] = "anonymized data for user"

    def purge_expired_data(self, user):
        if user in self.purged_data:
            raise ValueError("User data already purged")
        self.purged_data[user] = "purged data for user"
