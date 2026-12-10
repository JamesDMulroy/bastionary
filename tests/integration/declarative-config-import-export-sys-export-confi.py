# -*- coding: utf-8 -*-
import logging
import sys

from test_base import BaseIntegrationTest
from fixtures import config_manager

class TestDeclarativeConfigExportImport(BaseIntegrationTest):
    def test_declarative_config_import_export_happy_path(self):
        # Create test app and service instance
        app, instance = self._setup_instance()

        # Set config for import
        instance.config['export_config_key'] = 'value_to_export'

        # Import and export config with same key
        instance.config_manager.import_config_from_key('export_config_key')
        exported_config = instance.config.get('export_config_key')
        self.assertEqual(exported_config, 'value_to_export')

        # Set config for export
        instance.config['export_config_key'] = 'value_to_export_new'

        # Export config with different key
        exported_config = instance.config_manager.export_config_to_key('new_export_config_key')
        self.assertEqual(exported_config, 'value_to_export_new')

    def test_declarative_config_import_export_failure_path(self):
        # Create test app and service instance
        app, instance = self._setup_instance()

        # Set invalid config key
        instance.config['invalid_config_key'] = 'invalid_key'

        # Try to import non-existent key
        with self.assertRaises(Exception):
            instance.config_manager.import_config_from_key('non_existent_key')

        # Try to export non-existent key
        with self.assertRaises(Exception):
            instance.config_manager.export_config_to_key('non_existent_key')
