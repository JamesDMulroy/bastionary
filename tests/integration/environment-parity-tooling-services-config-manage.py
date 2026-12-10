import sys
import os
import json
from unittest import TestCase
from app import services

class TestConfigManagerParity(TestCase):
    def test_env_parity_staging_to_production(self):
        staging_config = {
            'roles': {'role1': 'value1', 'role2': 'value2'},
            'permissions': [1, 2, 3],
            'flags': {'flag1': 'value1', 'flag2': 'value2'},
            'webhooks': {'hook1': 'value1', 'hook2': 'value2'},
            'products': {'product1': 'value1', 'product2': 'value2'},
            'auth_hooks': {'auth1': 'value1', 'auth2': 'value2'}
        }
        export_path = '/tmp/staging_export.json'
        import_path = '/tmp/production_import.json'
        with open(export_path, 'w') as f:
            json.dump(services.sys.export_config(services.SYS.EXPORT_CONFIG), f)
        with open(import_path, 'w') as f:
            json.dump(services.sys.import_config(services.SYS.IMPORT_CONFIG), f)
        with open(export_path, 'r') as f:
            export_data = json.load(f)
        with open(import_path, 'r') as f:
            import_data = json.load(f)
        self.assertEqual(export_data, import_data)

    def test_env_parity_failure_staging_to_production(self):
        staging_config = {
            'roles': {'role1': 'value1', 'role2': 'value2'},
            'permissions': [1, 2, 3],
            'flags': {'flag1': 'value1', 'flag2': 'value2'},
            'webhooks': {'hook1': 'value1', 'hook2': 'value2'},
            'products': {'product1': 'value1', 'product2': 'value2'},
            'auth_hooks': {'auth1': 'value1', 'auth2': 'value2'}
        }
        staging_config['non_existent_key'] = 'value'
        export_path = '/tmp/staging_export.json'
        with open(export_path, 'w') as f:
            json.dump(services.sys.export_config(services.SYS.EXPORT_CONFIG), f)
        with open(export_path, 'r') as f:
            export_data = json.load(f)
        self.assertIn('non_existent_key', export_data)
