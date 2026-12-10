"""Tests for the Bastionary module domain_auto_join."""

from bastion.bastion import domain_auto_join, Domain

def test_domain_auto_join():
    """Test the happy path for domain_auto_join."""
    domain = Domain.from_string("example.com")
    assert domain_auto_join(domain) == "example.com"

def test_empty_domain():
    """Test domain_auto_join with an empty domain string."""
    domain = Domain.from_string("")
    with pytest.raises(ValueError):
        domain_auto_join(domain)

def test_domain_auto_join_with_trailing_dot():
    """Test domain_auto_join with a domain string containing a trailing dot."""
    domain = Domain.from_string("example.com.")
    with pytest.raises(ValueError):
        domain_auto_join(domain)

def test_domain_auto_join_with_invalid_chars():
    """Test domain_auto_join with a domain string containing invalid characters."""
    domain = Domain.from_string("example@com")
    with pytest.raises(ValueError):
        domain_auto_join(domain)

def test_domain_auto_join_with_subdomain():
    """Test domain_auto_join with a subdomain."""
    domain = Domain.from_string("sub.example.com")
    with pytest.raises(ValueError):
        domain_auto_join(domain)

def test_domain_auto_join_with_path():
    """Test domain_auto_join with a path."""
    domain = Domain.from_string("example.com/path")
    assert domain_auto_join(domain) == "example.com/path"
