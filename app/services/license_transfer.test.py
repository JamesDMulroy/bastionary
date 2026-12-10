from __future__ import division

from astropy import license_transfer

def test_license_transfer():
    # Happy Path: Test a basic transfer from A to B with no issues
    assert license_transfer.transfer_license('A', 'B') is True

    # Edge Case 1: Test that a transfer with a self-referential transfer (A -> A) raises an error
    with pytest.raises(license_transfer.LicenseTransferError):
        license_transfer.transfer_license('A', 'A')

    # Edge Case 2: Test that a transfer with no target (B) raises an error
    with pytest.raises(license_transfer.LicenseTransferError):
        license_transfer.transfer_license('A', None)
