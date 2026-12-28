"""A passkey signs a user in from the hosted login page, by email, without
revealing whether the email has an account or a passkey."""
import base64
import json
import types
from pathlib import Path

import pytest
from commands import definitions
from services import webauthn_service
from utils.errors import ValidationError

from config import get_settings

LOGIN_HTML = Path(__file__).resolve().parents[2] / "app" / "hosted" / "login.html"
LOGIN_JS = Path(__file__).resolve().parents[2] / "app" / "static" / "hosted" / "login.js"


class FakeDb:
    def __init__(self, user=None):
        self.user = user

    async def execute(self, _stmt):
        return types.SimpleNamespace(scalar_one_or_none=lambda: self.user)

    async def get(self, _model, key):
        return self.user if self.user is not None and self.user.id == key else None


@pytest.fixture
def svc(monkeypatch):
    seen = {}

    async def options(db, user_id, credentials, rp_id):
        seen["options"] = {"user_id": user_id, "credentials": credentials}
        return {"challenge_id": "ch", "publicKey": {"allowCredentials": [
            {"type": "public-key", "id": c["credential_id"]} for c in credentials]}}

    async def creds(db, user_id):
        return seen.get("creds", {}).get(user_id, [])

    async def cred(db, user_id, credential_id):
        return {"user_id": user_id, "credential_id": credential_id}

    async def verify(db, **kw):
        seen["verified"] = kw["credential"]

    async def passwordless(db, user, login_method, ip=None, device=None):
        seen["session"] = (user.id, login_method)
        return {"access_token": "at", "refresh_token": "rt", "user": user}

    monkeypatch.setattr(definitions.webauthn_svc, "generate_authentication_options", options)
    monkeypatch.setattr(definitions.webauthn_svc, "list_user_credentials", creds)
    monkeypatch.setattr(definitions.webauthn_svc, "get_user_credential", cred)
    monkeypatch.setattr(definitions.webauthn_svc, "verify_authentication", verify)
    monkeypatch.setattr(definitions.auth_svc, "passwordless_login", passwordless)
    monkeypatch.setattr(definitions, "_serialize_result", lambda r: {k: v for k, v in r.items() if k != "user"})
    return seen


def _response():
    data = json.dumps({"origin": get_settings().app_url}).encode()
    return {"response": {"clientDataJSON": base64.urlsafe_b64encode(data).decode().rstrip("=")}}


def _user(uid="11111111-1111-4111-8111-111111111111"):
    return types.SimpleNamespace(id=uid, email="a@example.test", is_active=True)


async def test_unknown_email_gets_a_stable_decoy(svc):
    first = await definitions.webauthn_login_options(FakeDb(), None, email=" Nobody@Example.test ")
    decoy = svc["options"]
    again = await definitions.webauthn_login_options(FakeDb(), None, email="nobody@example.test")
    assert first["user_id"] == again["user_id"] == decoy["user_id"]
    assert len(decoy["credentials"]) == 1
    assert first["publicKey"]["allowCredentials"] == again["publicKey"]["allowCredentials"]
    other = await definitions.webauthn_login_options(FakeDb(), None, email="someone@example.test")
    assert other["user_id"] != first["user_id"]


async def test_known_email_without_passkey_looks_like_unknown(svc):
    user = _user()
    out = await definitions.webauthn_login_options(FakeDb(user), None, email="a@example.test")
    assert out["user_id"] != user.id
    assert out["user_id"] == webauthn_service.decoy_login_subject("a@example.test")[0]


async def test_known_email_with_passkey_gets_its_credentials(svc):
    user = _user()
    svc["creds"] = {user.id: [{"credential_id": "real-cred"}]}
    out = await definitions.webauthn_login_options(FakeDb(user), None, email="a@example.test")
    assert out["user_id"] == user.id
    assert out["publicKey"]["allowCredentials"] == [{"type": "public-key", "id": "real-cred"}]


async def test_options_need_a_user_id_or_email(svc):
    with pytest.raises(ValidationError):
        await definitions.webauthn_login_options(FakeDb(), None)


async def test_sign_in_issues_a_session_through_the_login_pipeline(svc):
    user = _user()
    out = await definitions.webauthn_login_verify(FakeDb(user), None, challenge_id="ch", credential_id="real-cred",
                                                  user_id=user.id, response=_response(), sign_in=True)
    assert svc["session"] == (user.id, "webauthn")
    assert out["verified"] and out["access_token"] == "at" and "user" not in out


async def test_plain_verify_starts_no_session(svc):
    user = _user()
    out = await definitions.webauthn_login_verify(FakeDb(user), None, challenge_id="ch", credential_id="real-cred",
                                                  user_id=user.id, response=_response())
    assert "session" not in svc and "access_token" not in out


def test_login_page_signs_in_with_email_and_credential():
    text = LOGIN_HTML.read_text(encoding="utf-8") + LOGIN_JS.read_text(encoding="utf-8")
    assert "execNoAuth('WEBAUTHN.LOGIN_OPTIONS', { email: email })" in text
    assert "credential_id: cred.id, user_id: d.user_id, sign_in: true" in text
    assert "rp_id: location.hostname" not in text
