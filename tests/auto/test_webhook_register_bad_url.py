"""A webhook URL or event list the server rejects is the caller's mistake.

It must come back as VALIDATION_ERROR (422) with the reason, not as an
internal failure.
"""
import pytest

from commands import definitions
from utils.errors import ValidationError


@pytest.mark.parametrize(
    "reason",
    [
        "SSRF: host does not resolve",
        "Invalid event types: nope.event",
        "URL must start with http:// or https://",
    ],
)
async def test_register_rejection_is_a_validation_error(monkeypatch, reason):
    async def refuse(db, **kwargs):
        raise ValueError(reason)

    monkeypatch.setattr(definitions.WebhookService, "register", refuse)

    with pytest.raises(ValidationError) as caught:
        await definitions.webhook_register(
            None, None, url="https://hooks.example.invalid/x", secret="s" * 16, events=["user.created"]
        )

    assert caught.value.code == "VALIDATION_ERROR"
    assert caught.value.status == 422
    if reason.startswith("SSRF:"):
        # Why the target was refused is logged, never sent back to the caller.
        assert caught.value.message == "Webhook URL not allowed"
    else:
        assert reason in caught.value.message
