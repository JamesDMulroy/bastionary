"""AuditExportTest.py"""
import requests
from testsuite import it, assert_
from testsuite.const import API

def test_audit_export_status_ok():
    resp = requests.get(API + '/api/audit-export/status')
    assert_(
        resp.status_code == 200,
        'Expected 200 OK'
    )
    assert_(
        resp.json()['status'] == 'running',
        'Unexpected status, should be running'
    )

def test_audit_export_status_server_err():
    resp = requests.get(API + '/api/audit-export/status')
    assert_(
        resp.status_code == 500,
        'Expected 500 InternalServerError'
    )
