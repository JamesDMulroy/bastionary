"""WebAuthn RP ID and origin come from the server on every path, never the client."""
import base64
import json
import types

import pytest

from commands import definitions
from config import get_settings
from schemas import webauthn as schemas
from services import webauthn_rp
from utils.errors import AuthError

EVIL = {"rp_id": "evil.example", "rp_origin": "https://evil.example"}


def _assertion(origin):
    data = base64.urlsafe_b64encode(json.dumps({"origin": origin}).encode()).decode().rstrip("=")
    return {"user_id": "u1", "response": {"clientDataJSON": data}}


@pytest.fixture
def calls(monkeypatch):
    seen = {}

    def fake(name, result):
        async def f(*a, **kw):
            seen[name] = kw
            return result
        monkeypatch.setattr(definitions.webauthn_svc, name, f)

    cred = types.SimpleNamespace(credential_id="c1", device_name="d", created_at=types.SimpleNamespace(isoformat=lambda: "t"))
    fake("generate_registration_options", {})
    fake("verify_registration", cred)
    fake("list_user_credentials", [])
    fake("generate_authentication_options", {})
    fake("get_user_credential", {"user_id": "u1", "credential_id": "c1"})
    fake("verify_authentication", None)
    return seen


def test_schemas_take_no_rp_fields():
    for model in (schemas.WebAuthnRegisterOptionsParams, schemas.WebAuthnRegisterVerifyParams,
                  schemas.WebAuthnLoginOptionsParams, schemas.WebAuthnLoginVerifyParams):
        assert not {"rp_id", "rp_origin"} & set(model.model_fields)


async def test_command_handlers_ignore_client_rp(calls):
    app_url = get_settings().app_url
    rp_id = webauthn_rp.server_rp_id()
    user = types.SimpleNamespace(id="u1", username="u", display_name="U")
    await definitions.webauthn_register_options(None, user, **EVIL)
    await definitions.webauthn_register_verify(None, user, challenge_id="ch", response={}, **EVIL)
    await definitions.webauthn_login_options(None, None, user_id="u1", **EVIL)
    await definitions.webauthn_login_verify(None, None, challenge_id="ch", credential_id="c1",
                                            response=_assertion(app_url), **EVIL)
    assert {kw["rp_id"] for kw in calls.values() if "rp_id" in kw} == {rp_id}
    assert calls["verify_registration"]["rp_origin"] == app_url
    assert calls["verify_authentication"]["rp_origin"] == app_url


async def test_login_verify_rejects_foreign_origin(calls):
    with pytest.raises(AuthError):
        await definitions.webauthn_login_verify(None, None, challenge_id="ch", credential_id="c1",
                                                response=_assertion("https://evil.example"), **EVIL)
    assert "verify_authentication" not in calls


@pytest.mark.parametrize("response", [{}, {"response": {}}, {"response": {"clientDataJSON": "!!"}}])
def test_assertion_origin_rejects_missing_or_junk(response):
    with pytest.raises(AuthError):
        webauthn_rp.assertion_origin(response)
