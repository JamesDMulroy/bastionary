# -*- coding: utf-8 -*-
import pytest
from bastion import domain_verification_service

class TestDomainBasedRouting:
    def test_domain_routing_success(self):
        # Create a test user with a valid domain
        test_user = 'testuser@example.com'
        domain = test_user.split('@')[1]
        expected_idp_id = '12345'
        response = domain_verification_service.verify_domain(domain)
        assert response == expected_idp_id

    def test_domain_routing_failure(self):
        # Create a test user with an invalid domain
        test_user = 'testuser@nonexistentdomain.com'
        domain = test_user.split('@')[1]
        response = domain_verification_service.verify_domain(domain)
        assert response == 'unknown'
