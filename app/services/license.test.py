# -*- coding: utf-8 -*-

"""
Test the License module of Bastionary.
"""

from bastionary.license import License

def test_happy_path():
    """
    Test the happy path for License class.
    """
    # Create a new License instance
    license = License('MIT')
    # Check the license type
    assert license.type == 'MIT'

def test_invalid_license():
    """
    Test what happens when an invalid license type is given.
    """
    # Create a new License instance with an invalid type
    license = License('Invalid License')
    # Check the license type
    assert license.type == 'Unknown'

def test_licensing():
    """
    Test the licensing function of License class.
    """
    # Create a new License instance
    license = License('MIT')
    # Check the licensing function
    assert license.license == 'MIT'
