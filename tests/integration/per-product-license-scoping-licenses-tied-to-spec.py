from __future__ import absolute_import

# imports
import pytest
import numpy as np
import bastion

# tests
def test_per_product_license_scoping_happy_path():
    # setup
    app_features = {
        "my_app": ["feature1", "feature2"]
    }
    # happy path: feature flag enabled on app level
    flag = bastion.get_feature_flag("my_app")
    assert flag == "feature1"

def test_per_product_license_scoping_failure_path():
    # setup
    app_features = {
        "my_app": []
    }
    # failure path: no feature flag found on app level
    flag = bastion.get_feature_flag("my_app")
    assert flag == "unknown"
