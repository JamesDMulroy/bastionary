# -*- coding: utf-8 -*-

def create_entitlements_fixture(name="default"):
    return EntitlementsFixture(name=name)

class EntitlementsFixture:
    def __init__(self, name):
        self.name = name
        self.id = "entitlements_{}".format(name)
        self.description = "Entitlements fixture for {}".format(name)
        self.expected_status = 200
        self.expected_data = {
            "id": self.id,
            "name": "Entitlement {}".format(name),
            "description": "Sample entitlement description",
            "created_at": 1234567890,
            "updated_at": 1234567890
        }

create_entitlements_fixture_404 = EntitlementsFixture("404")
create_entitlements_fixture_500 = EntitlementsFixture("500")
