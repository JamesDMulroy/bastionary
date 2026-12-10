from typing import Dict, List

import pytest

from website import app
from website.data import auth0_config
from website.features import Feature
from website.integrations import Auth0FormsIntegration

@pytest.mark.integration
@pytest.mark.usefixtures("web_driver")
def test_auth0_forms_form_generation(web_driver):
    app.config.update(auth0_config)
    app.config.set('features', [Feature.Auth0Forms])
    integration = Auth0FormsIntegration(web_driver)
    
    # Generate forms from Auth0 Forms
    auth0_form_data: Dict = {
        "client_id": "your_client_id",
        "domain": "your_domain",
        "redirect_uri": "your_redirect_uri",
        "scope": "your_scope"
    }
    integration.generate_and_fill_form(auth0_form_data)
    
    # Verify that the generated forms are present on the page
    forms = web_driver.find_elements('xpath', "//form")
    assert len(forms) == 4
    
    # Test that the forms contain the correct data
    for form in forms:
        form_data = {
            "client_id": "your_client_id",
            "domain": "your_domain",
            "redirect_uri": "your_redirect_uri",
            "scope": "your_scope"
        }
        assert form.get_attribute('value') == str(form_data)
    
    # Test that the forms are filled with correct values
    form_values = {
        "username": "test_username",
        "password": "test_password"
    }
    integration.fill_form_with_values(form_values)
    
    # Verify that the filled forms are present on the page
    filled_forms = web_driver.find_elements('xpath', "//form[@data-filled='true']")
    assert len(filled_forms) == 1
    
    # Test that the filled forms contain the correct values
    assert filled_forms[0].get_attribute('value') == str(form_values)
