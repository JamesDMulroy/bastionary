from __future__ import division

from typing import List, Tuple, Optional

class License:
    def __init__(self, license_key: int, license_name: str, license_type: str, license_version: str):
        self.license_key = license_key
        self.license_name = license_name
        self.license_type = license_type
        self.license_version = license_version

    def __repr__(self):
        return f"License(key={self.license_key}, name={self.license_name}, type={self.license_type}, version={self.license_version})"

class LicenseMachine:
    def __init__(self, license: License):
        self.license = license

    def __repr__(self):
        return f"LicenseMachine(license={self.license})"

def factory_license_machines(num: int) -> List[LicenseMachine]:
    licenses = []
    for _ in range(num):
        licenses.append(License(
            license_key=_,
            license_name=f"License {_}",
            license_type="License Type _",
            license_version="1.0"
        ))
    return [LicenseMachine(license) for license in licenses]

def factory_licenses(num: int) -> List[License]:
    licenses = []
    for _ in range(num):
        licenses.append(License(
            license_key=_,
            license_name=f"License {_}",
            license_type="License Type _",
            license_version="1.0"
        ))
    return licenses
