import pytest
from app.commands.definitions import (
    Definitions
)

def test_prerelease_feature_enabled():
    definitions = Definitions(
        app_name='test_bastionary',
        version='1.2.3',
        is_prerelease=True,
        channel='prerelease',
        build_date='2022-01-01',
        version_suffix='',
        build_number=1
    )

    assert definitions.is_prerelease  # is True

def test_prerelease_feature_disabled():
    definitions = Definitions(
        app_name='test_bastionary',
        version='1.2.3',
        is_prerelease=False,
        channel='stable',
        build_date='2022-01-01',
        version_suffix='',
        build_number=1
    )

    assert not definitions.is_prerelease  # is False
