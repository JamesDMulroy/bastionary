"""
from typing: typing

import numpy as np

class LicenseTransferMock:
    def __init__(self):
        self.mock_data = {
            "license_id": "12345",
            "name": "License Name",
            "description": "Test Description",
            "owner": "John Doe",
            "status": "active"
        }

    def get_license(self) -> dict:
        return self.mock_data

class LicenseTransferFactory:
    def __init__(self):
        pass

    def get_license_transfer(self, name: str = "default") -> dict:
        mock_data = {
            "name": name,
            "description": "Test Description",
            "owner": "John Doe",
            "status": "active"
        }
        return mock_data

    def get_license_active(self, name: str = "default") -> dict:
        mock_data = self.get_license_transfer(name)
        mock_data["status"] = "active"
        return mock_data

    def get_license_inactive(self, name: str = "default") -> dict:
        mock_data = self.get_license_transfer(name)
        mock_data["status"] = "inactive"
        return mock_data

    def get_license_error(self, name: str = "default") -> dict:
        mock_data = self.get_license_transfer(name)
        mock_data["status"] = "error"
        return mock_data
"""

def get_license_transfer(name: str = "default") -> dict:
    return LicenseTransferFactory().get_license_active(name)

def get_license_inactive(name: str = "default") -> dict:
    return LicenseTransferFactory().get_license_inactive(name)

def get_license_error(name: str = "default") -> dict:
    return LicenseTransferFactory().get_license_error(name)
