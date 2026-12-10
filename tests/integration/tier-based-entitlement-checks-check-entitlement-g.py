import pytest

from app.entitlements import get_tier_features, check_entitlement

class MockEntitlement:
    def __init__(self, name, tier, features):
        self.name = name
        self.tier = tier
        self.features = features

def test_check_entitlement_passing():
    # Happy path test: check that a user with a valid tier has access to a feature
    entitlements = [
        MockEntitlement('feature1', 'tier1', ['feature1', 'feature2']),
        MockEntitlement('feature2', 'tier1', ['feature1', 'feature2']),
    ]
    user_tier = 'tier1'
    expected_features = ['feature1', 'feature2']
    result = check_entitlement(user_tier, entitlements)
    assert result == expected_features

def test_check_entitlement_failing():
    # Failure path test: check that a user with an invalid tier does not have access to a feature
    entitlements = [
        MockEntitlement('feature1', 'tier1', ['feature1', 'feature2']),
        MockEntitlement('feature2', 'tier1', ['feature1', 'feature2']),
    ]
    user_tier = 'tier2'
    expected_features = []
    result = check_entitlement(user_tier, entitlements)
    assert result == expected_features
