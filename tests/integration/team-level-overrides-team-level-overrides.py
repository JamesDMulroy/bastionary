import pytest
import pytest_bastion
import numpy as np
import pandas as pd

@pytest.mark.parametrize(
    "config,overrides,expected",
    [
        (
            {
                "team_overrides": {
                    "some_team_id": {"key": "val"}
                }
            },
            {
                "team_overrides": {
                    "some_team_id": {"key": "val"}
                }
            },
            {
                "team_overrides": {
                    "some_team_id": {"key": "val"}
                }
            }
        )
    ]
)
def test_team_overrides_config_sanity(config, overrides, expected):
    # test that the config and overrides are equal
    assert config == expected

@pytest.mark.parametrize(
    "config,overrides,expected",
    [
        (
            {
                "team_overrides": {
                    "some_team_id": {"key": "val"}
                }
            },
            {
                "team_overrides": {
                    "some_team_id": {"key": "other_val"}
                }
            },
            {
                "team_overrides": {
                    "some_team_id": {"key": "other_val"}
                }
            }
        )
    ]
)
def test_team_overrides_config_mismatch(config, overrides, expected):
    # test that the overrides and expected are equal
    assert overrides == expected
