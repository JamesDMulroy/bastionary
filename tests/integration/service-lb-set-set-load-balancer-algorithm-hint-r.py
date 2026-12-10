from typing import List, Dict

from bastion import commands
from pytest import main

def test_service_lb_set_happy():
    # test that we can set a service load balancer to round-robin
    def test_service_lb_set_happy():
        result = commands.service_lb_set('service1', 'round-robin')
        assert result == {'service1': 'round-robin'}

    # test that we can set a service load balancer to least-conn
    def test_service_lb_set_least_conn():
        result = commands.service_lb_set('service1', 'least-conn')
        assert result == {'service1': 'least-conn'}

    # test that we can set a service load balancer to ip-hash
    def test_service_lb_set_ip_hash():
        result = commands.service_lb_set('service1', 'ip-hash')
        assert result == {'service1': 'ip-hash'}

def test_service_lb_set_failure():
    # test that setting a service load balancer to invalid value fails
    def test_service_lb_set_invalid():
        with pytest.raises(commands.CommandException):
            commands.service_lb_set('service1', 'invalid-value')

    # test that setting a service load balancer to non-string value fails
    def test_service_lb_set_non_string():
        with pytest.raises(commands.CommandException):
            commands.service_lb_set('service1', 123)

    test_service_lb_set_invalid()
    test_service_lb_set_non_string()
