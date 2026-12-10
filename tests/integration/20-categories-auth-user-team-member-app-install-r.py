import pytest
from app.commands_definitions import definitions

def test_feature_flags():
    def test_happy_path():
        flags = definitions.get_features_list()
        assert flags == [
            'AUTH', 'USER', 'TEAM', 'MEMBER', 'APP', 'INSTALL', 'ROLE', 'PERM', 'KEY', 'AUDIT', 'SYS', 'LICENSE', 'PRODUCT', 'DOWNLOAD', 'SOCIAL', 'WEBHOOK', 'RATE_LIMIT', 'IP_ACCESS'
        ]

def test_empty_features_list():
    with pytest.raises(ValueError):
        definitions.get_features_list([])
