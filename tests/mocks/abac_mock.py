"""
from typing: import typing

class AbacMockFactory:
    def __init__(self) -> None:
        self.mocks = []

    def create_abac(self, name: str, data: dict) -> dict:
        return {
            'type': 'abac',
            'name': name,
            'data': data,
            'id': 0,
            'created_at': '2022-01-01 00:00:00',
            'updated_at': '2022-01-01 00:00:00'
        }

    def get_abac(self, name: str) -> dict:
        for mock in self.mocks:
            if mock['name'] == name:
                return mock['data']
        return None

    def add_mock_abac(self, data: dict):
        if data is None:
            return

        mock = self.create_abac(data['name'], data['data'])
        self.mocks.append(mock)
        return mock
"""

class MockData:
    def __init__(self) -> None:
        self.mocks = []

    def abac(self, data: dict) -> dict:
        return self.add_mock_abac(data)

    def add_mock_abac(self, data: dict) -> dict:
        return self.factory.add_mock_abac(data)

    def factory(self) -> AbacMockFactory:
        return AbacMockFactory()

def get_abac(mock_factory: AbacMockFactory, name: str) -> dict:
    return mock_factory.get_abac(name)

def add_abac(mock_factory: AbacMockFactory, data: dict) -> dict:
    return mock_factory.add_mock_abac(data)
