"""A form the server refuses gets one plain sentence, never "Request validation failed"."""
from error_handlers import _plain_validation_text, register_error_handlers
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, EmailStr, Field


class _Form(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=3, max_length=8)


def _client():
    app = FastAPI()
    register_error_handlers(app)

    @app.post("/f")
    def form(body: _Form):
        return {"ok": True}

    return TestClient(app)


def test_a_reserved_address_says_enter_a_valid_email():
    r = _client().post("/f", json={"email": "admin@site.test", "display_name": "abcd"})
    assert r.status_code == 422
    assert r.json()["detail"] == "Enter a valid email address."
    assert r.json()["errors"][0]["field"] == "body.email"


def test_the_reply_never_echoes_what_was_typed():
    r = _client().post("/f", json={"email": "secret-value@site.test", "display_name": "abcd"})
    assert "secret-value" not in r.text


def test_each_kind_of_problem_reads_plainly():
    assert _plain_validation_text([{"loc": ("body", "display_name"), "type": "missing"}]) == "Display name is required."
    assert _plain_validation_text([{"loc": ("body", "display_name"), "type": "string_too_short"}]) == "Display name is too short."
    assert _plain_validation_text([{"loc": ("body", "display_name"), "type": "string_too_long"}]) == "Display name is too long."
    assert _plain_validation_text([{"loc": ("query", "limit"), "type": "int_parsing"}]) == "Check the limit: that value is not accepted."
    assert _plain_validation_text([{"loc": ("body", "items", 0, "email"), "type": "value_error"}]) == "Enter a valid email address."
    assert _plain_validation_text([{"loc": ("body",), "type": "json_invalid"}]) == "Check the form and try again."
    assert _plain_validation_text([]) == "Check the form and try again."
    assert "validation failed" not in _plain_validation_text([{"loc": ("body", "x"), "type": "y"}]).lower()
