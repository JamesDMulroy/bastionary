# test_add_compliance_and_experiments.py

import pytest
import re

class TestVersion4d2b8f7e9c10:
    def test_version(self):
        from alembic import base  # no relative imports

        # Define a function to test the compliance and experiments pattern
        def test_pattern():
            # Define a pattern to match the compliance and experiments format
            pattern = r'^SF-\d{2}\w{3}\w{4}$'
            # Test the pattern
            assert re.match(pattern, 'SF-123456')

        # Define a function to test the failure path
        def test_pattern_failure():
            # Define a pattern to match the failure path
            pattern = r'^(SF-123456|SF-1234X|SF-1234A)$'
            # Test the pattern
            with pytest.raises(AssertionError):
                re.match(pattern, 'SF-1234X')

        # Run the tests
        test_pattern()
        with pytest.raises(AssertionError):
            test_pattern_failure()
