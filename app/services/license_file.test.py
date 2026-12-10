from license_file import LicenseFile

def test_license_file():
    lf = LicenseFile('LICENSE')
    assert lf.license == 'MIT License'
    assert lf.year == 2021

    # edge case
    lf = LicenseFile('LICENSE2')
    assert lf.license is None
    assert lf.year is None

    # edge case
    lf = LicenseFile('nonexisting_license.txt')
    assert lf.license is None
    assert lf.year is None
