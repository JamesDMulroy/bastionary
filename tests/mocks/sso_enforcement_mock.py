from typing import List, Optional

class SSOEnforcementMock:
    def __init__(self, name: str, value: int, enabled: bool, description: str):
        self.name = name
        self.value = value
        self.enabled = enabled
        self.description = description

    def __eq__(self, other: 'SSOEnforcementMock') -> bool:
        return self.name == other.name and self.value == other.value and self.enabled == other.enabled and self.description == other.description

def create_sso_enforcement(name: str, value: int, enabled: bool, description: str) -> SSOEnforcementMock:
    return SSOEnforcementMock(name, value, enabled, description)

def get_sso_enforcements() -> List[SSOEnforcementMock]:
    return [
        create_sso_enforcement('sso_enforcement_1', 0x01, True, 'Enforcement 1'),
        create_sso_enforcement('sso_enforcement_2', 0x02, True, 'Enforcement 2'),
        create_sso_enforcement('sso_enforcement_3', 0x03, False, 'Enforcement 3'),
    ]
