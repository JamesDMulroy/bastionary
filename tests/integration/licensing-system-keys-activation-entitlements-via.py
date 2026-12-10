# pytest -s tests/license_test.py

import pytest
import os
from app.services import license

class LicenseTests:
    def test_license_activation(self):
        # Test that the license activation works as expected
        os.environ['LICENSE_KEY'] = 'TEST_LICENSE_KEY'
        license.activate_license('TEST_LICENSE_KEY')
        assert os.getenv('LICENSE_STATUS') == 'active'

    def test_license_incorrect_activation(self):
        # Test that the license activation with an incorrect key fails
        os.environ['LICENSE_KEY'] = 'INVALID_LICENSE_KEY'
        with pytest.raises(SystemExit):
            license.activate_license('INVALID_LICENSE_KEY')
        assert os.getenv('LICENSE_STATUS') == 'inactive'
