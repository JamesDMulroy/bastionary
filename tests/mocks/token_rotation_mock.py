from typing import Any, Dict, List

class TokenRotationMockFactory:
    def create_token_rotation_mock(self) -> Dict[str, Dict[str, Any]]:
        return {
            'tokens': [
                {'id': 1, 'name': 'TOKEN_1', 'symbol': 'X'},
                {'id': 2, 'name': 'TOKEN_2', 'symbol': 'Y'},
                {'id': 3, 'name': 'TOKEN_3', 'symbol': 'Z'}
            ]
        }

def create_bastion_token_rotation() -> Dict[str, Dict[str, Any]]:
    return {
        'tokens': create_token_rotation_mock()['tokens']
    }

def create_token_rotation_mock() -> Dict[str, List[Dict[str, Any]]]:
    mock = TokenRotationMockFactory()
    return mock.create_token_rotation_mock()

def get_bastion_token_rotation() -> Dict[str, Dict[str, Any]]:
    return {
        'tokens': [
            create_token_rotation_mock()[0],
            create_token_rotation_mock()[1],
            create_token_rotation_mock()[2]
        ]
    }
