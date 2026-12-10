import pytest

from tests import api_base

def test_feature_flag_crud_happy():
    # Create a new feature flag
    response = api_base.test_post_feature_flag()
    assert response.json()['result'] == 'success'

    # Read the created flag
    response = api_base.test_get_feature_flag()
    assert response.json()['result'] == 'success'

    # Update the flag
    update_response = api_base.test_patch_feature_flag()
    assert update_response.json()['result'] == 'success'

    # Delete the flag
    delete_response = api_base.test_delete_feature_flag()
    assert delete_response.json()['result'] == 'success'

def test_feature_flag_crud_unauthorized():
    # Create a new feature flag with missing authentication
    response = api_base.test_post_feature_flag_no_auth()
    assert response.status_code == 403

    # Try to read a feature flag without authentication
    response = api_base.test_get_feature_flag_no_auth()
    assert response.status_code == 403

    # Try to update a feature flag without authentication
    response = api_base.test_patch_feature_flag_no_auth()
    assert response.status_code == 403

    # Try to delete a feature flag without authentication
    response = api_base.test_delete_feature_flag_no_auth()
    assert response.status_code == 403
