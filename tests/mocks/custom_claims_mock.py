"""Mock factory for Bastionary module `custom_claims`."""
import unittest
from unittest.mock import Mock

class ClaimsMockFactory:
    def __init__(self):
        self.claims = {}

    def get_claim_factory(self, type):
        return self.claims[type]

    def create_claim(self, type, *args, **kwargs):
        return self.claims[type](**kwargs)

    def create_claim_instance(self, claim_type, **kwargs):
        claim = self.claims[claim_type]()
        claim.__dict__.update(kwargs)
        return claim

    def get_all_claims(self):
        return list(self.claims.values())

    def get_claim_by_id(self, claim_id):
        return self.claims[claim_id]

def create_claim_factory():
    return ClaimsMockFactory()

class Claim:
    def __init__(self, id, **kwargs):
        self.id = id

class ClaimA(Claim):
    def __init__(self, id, **kwargs):
        super().__init__(id, **kwargs)

class ClaimB(Claim):
    def __init__(self, id, **kwargs):
        super().__init__(id, **kwargs)

class ClaimC(Claim):
    def __init__(self, id, **kwargs):
        super().__init__(id, **kwargs)

class ClaimsMockFactory:
    def __init__(self):
        self.claims = {
            'A': Mock(name='claim_a'),
            'B': Mock(name='claim_b'),
            'C': Mock(name='claim_c')
        }

    def create_claim(self, type):
        return self.claims[type]

def create_claims_mock_factory():
    return ClaimsMockFactory()
