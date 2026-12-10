import pytest

from bastion import FeatureRegistry, FeatureState

def test_flag_evaluation_happy_path():
    class HappyPathFeature(Feature):
        def is_enabled(self, context):
            return True

    class HappyPathUser(User):
        def get_flags(self):
            return {"HAPPY_PATH_FLAG": "enabled"}

    registry = FeatureRegistry()
    state = FeatureState()

    feature = HappyPathFeature(registry, state)
    user = HappyPathUser()

    flags = feature.evaluate(user)

    assert flags["HAPPY_PATH_FLAG"] == "enabled"

def test_flag_evaluation_failure_path():
    class FailurePathFeature(Feature):
        def is_enabled(self, context):
            return False

    class FailurePathUser(User):
        def get_flags(self):
            return {"FAILURE_PATH_FLAG": "enabled"}

    registry = FeatureRegistry()
    state = FeatureState()

    feature = FailurePathFeature(registry, state)
    user = FailurePathUser()

    flags = feature.evaluate(user)

    assert flags == {}
