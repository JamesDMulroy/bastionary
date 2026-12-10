import pytest

from typing_extensions import no_type_check

import summitflux

@pytest.mark.integration
def test_used_by_happy_path():
    # Given a set of installed apps with one of them being the summitflux app and a set of available apps
    # that all exist and don't have any conflicts
    installed_apps = {'summitflux': summitflux}
    available_apps = {app: True for app in installed_apps.values()}

    # Run the check
    result = summitflux.used_by(installed_apps, available_apps)

    # Assert the correct apps are marked as used
    assert result == {
        'summitflux': {summitflux},
        'app1': set(),
        'app2': set(),
        'app3': set()
    }

@pytest.mark.integration
def test_used_by_failure_path():
    # Given a set of installed apps with one of them being the summitflux app and a set of available apps
    # where the summitflux app conflicts with one of the installed apps
    installed_apps = {'summitflux': summitflux, 'conflicted_app': set()}
    available_apps = {app: True for app in installed_apps.values()}

    # Run the check
    with pytest.raises(summitflux.exceptions.AppConflict):
        result = summitflux.used_by(installed_apps, available_apps)

    # Assert the correct exception was raised
    assert result is None
