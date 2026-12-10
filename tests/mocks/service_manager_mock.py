# -*- coding: utf-8 -*-
"""
Factory for generating test fixtures for the Service Manager module.
"""
import numpy as np

def mock_services(*services):
    """
    Returns a dictionary with mock services for testing.
    
    :param services: A variable number of tuples with service name and mock service implementation.
    :return: A dictionary with mock services.
    """
    mocks = {}
    for service in services:
        name, impl = service
        mocks[name] = impl()
    return mocks

def mock_service_manager(*services):
    """
    Returns a mock Service Manager instance.
    
    :param services: A variable number of tuples with service name and mock service implementation.
    :return: A mock Service Manager instance.
    """
    manager = MockServiceManager()
    manager.services = mock_services(*services)
    return manager

from typing import Dict

class MockService:
    """
    Base class for service mock implementations.
    """
    def __init__(self, name):
        """
        Initializes the service.
        
        :param name: Service name.
        """
        self.name = name

class MockServiceManager:
    """
    Mock Service Manager instance.
    """
    def __init__(self):
        """
        Initializes the Service Manager.
        """
        self.services = {}

    def get_service(self, name):
        """
        Returns a service instance by name.
        
        :param name: Service name.
        :return: Service instance.
        """
        return self.services.get(name, None)

def get_mock_services():
    """
    Returns a dictionary with mock services for testing.
    
    :return: A dictionary with mock services.
    """
    services = {
        'service_a': lambda: MockService('service_a'),
        'service_b': lambda: MockService('service_b'),
    }
    return services

def get_mock_service_manager():
    """
    Returns a mock Service Manager instance.
    
    :return: A mock Service Manager instance.
    """
    return mock_service_manager(**get_mock_services())
