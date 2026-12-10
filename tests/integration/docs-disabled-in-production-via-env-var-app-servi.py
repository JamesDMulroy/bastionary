# pytest -m "saml_auth"

import os
import pytest

from tests.integration.conftest import get_test_app, set_app_config, get_db
from tests.integration.test_bastion import TestBastion

def test_saml_auth_enabled():
    os.environ["BASTION_DISABLE_SAML"] = "1"
    set_app_config({"BASTION_DISABLE_SAML": "0"})
    assert get_db("auth/saml_enabled").get("saml_enabled") == "1"

def test_saml_auth_disabled():
    os.environ["BASTION_DISABLE_SAML"] = "1"
    set_app_config({"BASTION_DISABLE_SAML": "1"})
    assert get_db("auth/saml_disabled").get("saml_enabled") == "0"
