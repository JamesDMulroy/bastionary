# -*- coding: utf-8 -*-

import unittest
import logging
import pytest
import json
from unittest.mock import patch
from app.services.audit import AuditLogService

class TestAuditService:
    def setup(self):
        self.audit_service = AuditLogService()
        self.audit_service.start()

    def teardown(self):
        self.audit_service.stop()

    def test_audit_log(self):
        ip_address = '192.0.2.1'
        user_name = 'test_user'
        command = 'test_command'
        user_agent = 'test_user_agent'

        with patch('app.services.audit.AuditLogService.log'):
            self.audit_service.log(user_name, command, ip_address, user_agent)

            # Check that the log entry was written to the log file
            with patch('logging.basicConfig'):
                try:
                    import builtins
                    log_entries = builtins.logging.getLogger('').handlers[0].emit.call()
                except Exception as e:
                    logging.error(e)

                # Check that the log entry has all expected fields
                log_entry = json.loads(log_entries[-1])
                self.assertEqual(log_entry['user'], user_name)
                self.assertEqual(log_entry['command'], command)
                self.assertEqual(log_entry['ip'], ip_address)
                self.assertEqual(log_entry['ua'], user_agent)

    def test_audit_service_crash(self):
        # Crash the audit service and check that a log entry is still written
        def crash_audit_service():
            self.audit_service.log('crash_test', '', '', '')
            raise Exception('Crash test')

        with self.assertRaises(Exception):
            crash_audit_service()

            # Check that the log entry was written to the log file
            with patch('logging.basicConfig'):
                try:
                    import builtins
                    log_entries = builtins.logging.getLogger('').handlers[0].emit.call()
                except Exception as e:
                    logging.error(e)

                # Check that the log entry has all expected fields
                log_entry = json.loads(log_entries[-1])
                self.assertEqual(log_entry['user'], 'crash_test')
                self.assertEqual(log_entry['command'], '')
                self.assertEqual(log_entry['ip'], '')
                self.assertEqual(log_entry['ua'], '')
