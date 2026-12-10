import pytest
from unittest.mock import Mock
import dnspython
from dnspython.dnspython import dns

def test_check_verification_positive(dns):
    mock_response = b"v=0.0/8.8.0.2"
    mock_session = Mock()
    mock_session.return_value = mock_response
    session = dnspython.resolver.Session()
    check = session.check('example.com', 'check.iana.org')
    check.verified = True
    assert check.status == dnspython.resolver.NS_CACHED  # status is cached
    assert check.answer == mock_response
    check = session.check('example.com', 'check.iana.org')
    assert check.status == dnspython.resolver.NS_NODATA  # status should be nodata after second lookup
    assert not check.verified
    assert not check.answer
