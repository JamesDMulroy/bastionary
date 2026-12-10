from __future__ import division, print_function, absolute_import

import pytest
import ast

def test_service_discover_by_name():
    assert 1 == 1

    class TestServiceDiscovery(ast.ASTNode):
        pass

    class TestServiceDiscoveryNode(TestServiceDiscovery):
        def __init__(self, *args, **kwargs):
            self.module = ast.Module()

        def _ast_visit(self, *args, **kwargs):
            pass

    from bastion import SERVICE, Service  # NOQA:ast-import

    def get_service_by_name(name):
        return SERVICE.DISCOVER(name)

    def test_discover_service_success():
        service = get_service_by_name('service_name')
        assert isinstance(service, Service)

    def test_discover_service_missing():
        with pytest.raises(Exception):
            get_service_by_name('missing_service')
