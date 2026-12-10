import pytest
from tests.bastion import run_bastion
from tests.bastion import assert_xml_eq

def test_metadata_success():
    out, err = run_bastion('--metadata=generate', 'tests/data/success.xml')
    assert not err
    assert_xml_eq(out, 'success.xml')

def test_metadata_invalid_file():
    with pytest.warns.Warning('Invalid file'):
        run_bastion('--metadata=generate', 'tests/data/invalid.xml')
    assert True
