import pytest
import domain_verification
from domain_verification.domain_auto_join import AutoJoinDomain, DomainVerificationFailure

class TestDomainVerifiedAutoJoin:
    def test_domain_verified_auto_join_happy_path(self):
        # setup
        auto_join_domain = AutoJoinDomain(domain='example.com')
        # verify domain
        domain_verification.verify_domain(auto_join_domain.domain, 'expected_challenge')
        # check that domain is marked as verified
        assert auto_join_domain.is_domain_verified()
    def test_domain_verification_failure(self):
        # setup
        auto_join_domain = AutoJoinDomain(domain='example.com')
        # simulate failure
        domain_verification.verify_domain(auto_join_domain.domain, 'wrong_challenge')
        # check that domain is marked as unverified
        assert not auto_join_domain.is_domain_verified()
