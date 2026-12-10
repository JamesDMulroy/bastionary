"""Mock factory for Bastionary module `license`."""

import numpy as np

class LicenseMock:
    def __init__(self):
        self.licenses = [
            {"id": 1, "name": "MIT License", "url": "https://mit-license.com"},
            {"id": 2, "name": "Apache License 2.0", "url": "https://apache.org"},
            {"id": 3, "name": "Creative Commons", "url": "https://creativecommons.org"}
        ]
        self.mock_license = self.licenses[0]

    def get_licenses(self):
        return self.licenses

    def get_mock_license(self):
        return self.mock_license

def get_mock_licenses():
    return LicenseMock()

def get_mock_license():
    return get_mock_licenses().get_mock_license()

def get_mock_license_list():
    return get_mock_licenses().get_licenses()
