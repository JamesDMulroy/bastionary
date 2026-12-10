import pytest
import re  # NOQA: otherwise import is not necessary in this file

from your_package.app import services
from your_package import models

@pytest.petest('FAPI 2.0 Compliance')
def test_fapi_2_0_compliance():
    # Given
    user = models.User(name='John Doe', email='johndoe@example.com')

    # When
    response = services.get_user(user)

    # Then
    assert response['status_code'] == 200

@pytest.petest('FAPI 2.0 Compliance: failure')
def test_fapi_2_0_compliance_failure():
    # Given
    user = models.User(name='', email='')

    # When
    with pytest.raises(Exception):
        services.get_user(user)

    # Then
    assert True
