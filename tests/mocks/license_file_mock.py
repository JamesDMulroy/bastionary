"""
import random

def license_file_factory(license_type):
    return {
        "name": random.choice(["MIT License", "Apache License 2.0", "GPLv2+"]),
        "version": f"v{random.randint(1, 10)}",
        "license_file": f"License {license_type} v{random.randint(1, 10)}"
    }

def license_type_factory():
    return random.choice(["MIT License", "Apache License 2.0", "GPLv2+"])
"""
