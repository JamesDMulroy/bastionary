# pytest -v

import pytest

from app.services.webauthn_service import WebAuthNService

def test_quickstart_guide_webauthn_service_happy_path():
    service = WebAuthNService()
    assert service.get_quickstart_guide() == "https://example.com/quickstart-guide"

def test_quickstart_guide_webauthn_service_missing_url():
    service = WebAuthNService()
    assert service.get_quickstart_guide() == "Error: Quickstart guide URL not set"

def test_quickstart_guide_webauthn_service_non_string_url():
    service = WebAuthNService()
    service.set_quickstart_guide_url("https://example.com/quickstart-guide")
    with pytest.raises(TypeError):
        service.get_quickstart_guide()

def test_quickstart_guide_webauthn_service_empty_string_url():
    service = WebAuthNService()
    service.set_quickstart_guide_url("")
    assert service.get_quickstart_guide() == "Error: Quickstart guide URL not set"
