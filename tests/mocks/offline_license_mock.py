from typing import Dict, Any

class License:
    def __init__(self, name: str, version: str, description: str):
        self.name = name
        self.version = version
        self.description = description

class OfflineLicense(license.License):
    def __init__(self, name: str, version: str, description: str):
        super().__init__(name, version, description)

def create_license(name: str, version: str, description: str) -> License:
    return OfflineLicense(name, version, description)

def create_offline_license() -> OfflineLicense:
    return create_license("Offline License", "1.0.0", "This is an offline license.")

def create_valid_license() -> OfflineLicense:
    return create_license("Valid License", "1.0.0", "This is a valid license.")

def create_invalid_license() -> OfflineLicense:
    return create_license("Invalid License", "1.1.1", "This is an invalid license.")
