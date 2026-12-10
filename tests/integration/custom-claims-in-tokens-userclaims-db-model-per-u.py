import pytest
import json
from app import db
from app import commands
from app import router
from app import models
from app import services
from app import utils
from tests import helpers

class TestCustomClaims:
    def setup(self):
        self.user_id = 1
        self.custom_claim_id = 1
        self.user = services.users.create(
            name="Test User",
            email="test@example.com"
        )
        self.custom_claim = services.custom_claims.create(
            name="Test Claim",
            value="Test Value",
            user_id=self.user_id
        )

    def test_get_custom_claim(self):
        custom_claim = services.custom_claims.get(self.custom_claim_id)
        assert custom_claim is not None
        assert custom_claim.name == "Test Claim"
        assert custom_claim.value == "Test Value"
        assert custom_claim.user_id == self.user_id

    def test_get_custom_claim_not_found(self):
        custom_claim = services.custom_claims.get(99999)
        assert custom_claim is None

    def test_update_custom_claim(self):
        custom_claim = services.custom_claims.update(
            custom_claim_id=self.custom_claim_id,
            name="Updated Test Claim",
            value="Updated Test Value"
        )
        assert custom_claim is not None
        assert custom_claim.name == "Updated Test Claim"
        assert custom_claim.value == "Updated Test Value"

    def test_delete_custom_claim(self):
        deleted = services.custom_claims.delete(self.custom_claim_id)
        assert deleted == True

    def teardown(self):
        services.custom_claims.delete(self.custom_claim_id)
        services.users.delete(self.user_id)
