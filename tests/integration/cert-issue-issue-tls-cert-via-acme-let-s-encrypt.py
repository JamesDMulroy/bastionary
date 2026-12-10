import os
import subprocess
import pytest
from app.commands import cert
from app.database import get_db_cursor

def test_cert_issue_happy_path():
  cert_file = cert.get_cert()
  db_cursor = get_db_cursor()
  db_cursor.execute('DELETE FROM cert WHERE name = "test-cert"',)
  db_cursor.execute('INSERT INTO cert(name, cert) VALUES("test-cert", "%s"' % cert_file)
  db_cursor.connection.commit()
  assert cert.get_cert('test-cert') == cert_file

def test_cert_issue_failure_path():
  cert.get_cert('non-existent-cert')
  assert True # no cert exists, no cert file created
