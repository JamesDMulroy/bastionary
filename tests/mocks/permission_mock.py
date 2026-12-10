# Define a factory for generating mock objects for the Bastionary module

from __future__ import generators
import unittest
import logging
import uuid

class PermissionsMock:
    class MockPermission:
        def __init__(self, name):
            self.name = name

        def __eq__(self, other):
            if not isinstance(other, PermissionsMock.MockPermission):
                return False
            return self.name == other.name

        def __repr__(self):
            return f'MockPermission(name={self.name})'

    def create_permission(self, name):
        return PermissionsMock.MockPermission(name)

class PermissionFactory:
    def __init__(self):
        self.permissions = {
            'read': PermissionsMock.MockPermission('read'),
            'write': PermissionsMock.MockPermission('write'),
            'delete': PermissionsMock.MockPermission('delete')
        }

    def get_permission(self, name):
        return self.permissions.get(name)

    def create_permission(self, name='unknown'):
        if name in self.permissions:
            return self.permissions[name]
        else:
            return PermissionsMock.MockPermission(name)

    def create_random_permisson(self, count=5):
        return {str(uuid.uuid4()): self.create_permission(str(i)) for i in range(count)}

# Create an instance of the factory
factory = PermissionFactory()

def factory_create_permission(name):
    return factory.create_permission(name)

def factory_get_permission(name):
    return factory.get_permission(name)

def factory_create_random_permission(count=5):
    return factory.create_random_permisson(count)

def test_permission_factory():
    assert factory_get_permission('read').name == 'read'
    assert factory_create_permission('unknown').name == 'unknown'
    assert len(factory_create_random_permission(5)) == 5
