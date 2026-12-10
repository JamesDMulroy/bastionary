from consent import ConsentManager

def test_consent_manager():
    cm = ConsentManager()
    assert cm.get_consents() == []

    # Test happy path: create consent with default config
    cm.add_consent('default')
    assert cm.get_consents() == ['default']

    # Test edge case: create consent with invalid config
    try:
        cm.add_consent('non-existent-config')
        assert False, 'Expected ValueError'
    except ValueError:
        pass

    # Test edge case: create duplicate consent with no warning
    cm.add_consent('default')
    cm.add_consent('default')
    assert cm.get_consents() == ['default']  # duplicate not added
