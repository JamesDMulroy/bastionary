"""
# Factory class for generating mock data for the 'config_audit' module

import random
import datetime
import uuid

class ConfigAuditMockFactory:
    def __init__(self):
        self.users = []
        self.groups = []
        self.configs = []

    def user(self):
        username = 'user' + str(uuid.uuid4())
        return {
            'username': username,
            'email': 'user@' + username + '.example.com',
            'created_at': (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(),
            'updated_at': (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(),
        }

    def group(self):
        name = 'group' + str(uuid.uuid4())
        return {
            'name': name,
            'description': name.capitalize() + ' Description',
        }

    def config(self):
        user = self.user()
        group = self.group()
        config = {
            'name': 'config' + str(uuid.uuid4()),
            'created_at': (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(),
            'updated_at': (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(),
            'user_id': user['username'],
            'group_id': group['name'],
        }
        self.configs.append(config)
        return config

    def get_config(self):
        return {
            'users': self.users,
            'groups': self.groups,
            'configs': self.configs,
        }

# Export functions

def export_users():
    factory = ConfigAuditMockFactory()
    return [factory.user() for _ in range(5)]

def export_groups():
    factory = ConfigAuditMockFactory()
    return [factory.group() for _ in range(5)]

def export_configs():
    factory = ConfigAuditMockFactory()
    return [factory.config() for _ in range(5)]

def export_config():
    factory = ConfigAuditMockFactory()
    return factory.get_config()
"""
