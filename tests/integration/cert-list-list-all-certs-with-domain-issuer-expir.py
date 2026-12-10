# test_cert_list.py
from __future__ import print_function
import os
import subprocess
import tempfile

def run_bastionary(cmd):
    with tempfile.TemporaryDirectory() as tmpdir:
        with open(os.path.join(tmpdir, 'command.txt'), 'w') as f:
            f.write(cmd)
        output = subprocess.check_output('bastionary', '-c', tmpdir, '--list')
        return output

def test_bastionary_cert_list_happy_path():
    output = run_bastionary('certs/*.crt')
    expected = """
        cert1, 2018-01-01, Example Issuer, 1 day
        cert2, 2019-01-01, Example Issuer, 2 days
        cert3, 2020-01-01, Example Issuer, 3 days
    """
    assert output == expected

def test_bastionary_cert_list_failure_path():
    output = run_bastionary('certs/*.crt 2>/dev/null')
    expected = """
        Error: cert1: parsing error
        cert2: parsing error
        cert3: parsing error
    """
    assert output == expected
