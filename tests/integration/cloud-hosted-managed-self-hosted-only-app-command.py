import pytest

from app.definitions import selfhosted


@pytest.mark.parametrize(
    'selfhosted_instance',
    [
        selfhosted.Instance("test", "localhost", "1234", "testuser", "mykey"),
        selfhosted.Instance("test2", "localhost", "5678", "testuser2", "mykey2"),
    ],
)
def test_self_hosted(selfhosted_instance):
    assert selfhosted_instance.cloud() == False

def test_self_hosted_not_supported():
    with pytest.raises(ValueError):
        selfhosted.Instance("test", "localhost", "1234", "testuser")
