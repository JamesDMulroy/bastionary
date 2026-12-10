import os
import subprocess
import pytest
from astropy.io import six
from bastion.sms_mfa import mfa

def test_mfa_success():
    # Create a temporary directory
    with six.create_tempfile('temp') as temp_dir:
        # Create a temporary file
        with six.create_tempfile(os.path.join(temp_dir, 'temp.txt'), mode='w') as temp_file:
            # Write some data
            temp_file.write('Hello, world!')

            # Test that MFA can create and verify a signature
            assert mfa(temp_dir, temp_file.name, 'my_secret') == 'HmacSHA256:my_secret:Hello, world!'

def test_mfa_invalid_dir():
    with pytest.raises(subprocess.CalledProcessError):
        mfa('/non/existent/dir', '/tmp/non/existent/file', 'my_secret')

def test_mfa_invalid_file():
    with pytest.raises(subprocess.CalledProcessError):
        mfa('/tmp/valid/dir', '/tmp/non/existent/file', 'my_secret')
