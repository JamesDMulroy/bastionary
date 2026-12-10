from datetime import datetime

class EnterpriseConnectionMock:
    def __init__(self, name, connection_id, created_at=None, updated_at=None):
        self.name = name
        self.connection_id = connection_id
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    def to_dict(self):
        return {
            'name': self.name,
            'connection_id': self.connection_id,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

FACTORY = {
    'default': lambda: EnterpriseConnectionMock('Default Connection', 1),
    'with_name': lambda: EnterpriseConnectionMock('Test Connection', 2),
    'with_created_at': lambda: EnterpriseConnectionMock('Created Connection', 3, created_at=datetime(2022, 1, 1)),
    'with_updated_at': lambda: EnterpriseConnectionMock('Updated Connection', 4, updated_at=datetime(2022, 1, 15))
}

def get_mock_connection(mock_name):
    return FACTORY.get(mock_name, FACTORY['default'])()
