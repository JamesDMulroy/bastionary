import pytest
from app import definitions

@pytest.mark.parametrize("definition,expected_output", [
    {"id": 123, "data": "some data", "sha256": "some hash"},
    {"id": 456, "data": "other data", "sha256": "other hash"}
])
def test_integrity_verification(definition):
    assert definitions.verify_integrity(definition["id"], definition["data"], definition["sha256"]) == definition["id"]

@pytest.mark.parametrize("definition,expected_output", [
    {"id": 123, "data": "some data", "sha256": "other hash"},
    {"id": 456, "data": "other data", "sha256": "some hash"}
])
def test_integrity_verification_failure(definition):
    with pytest.raises(AssertionError):
        definitions.verify_integrity(definition["id"], definition["data"], definition["sha256"])
