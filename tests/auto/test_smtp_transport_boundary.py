"""Preserve the deployed remote-SMTP no-cleartext fallback boundary."""
from email.message import EmailMessage
from types import SimpleNamespace
import smtplib

import pytest

from services.mail_dispatcher import _send_smtp_with_compatibility


@pytest.mark.parametrize("host", ["smtp.example.invalid", "198.51.100.10"])
def test_remote_smtp_without_starttls_never_retries_cleartext(host):
    calls = []

    def smtp(settings, message, context, use_auth=True):
        calls.append((context, use_auth))
        if context is not None:
            raise smtplib.SMTPNotSupportedError("STARTTLS not advertised")
        # Simulate the unsafe server accepting a cleartext retry.

    with pytest.raises(smtplib.SMTPNotSupportedError):
        _send_smtp_with_compatibility(
            smtp, SimpleNamespace(smtp_host=host), EmailMessage()
        )

    assert len(calls) == 1
    assert calls[0][0] is not None
    assert calls[0][1] is True


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1"])
@pytest.mark.parametrize("auth_unsupported", [False, True])
def test_local_smtp_compatibility_remains_bounded_to_localhost(host, auth_unsupported):
    calls = []

    def smtp(settings, message, context, use_auth=True):
        calls.append((context, use_auth))
        if context is not None:
            raise smtplib.SMTPNotSupportedError("STARTTLS not advertised")
        if use_auth and auth_unsupported:
            raise smtplib.SMTPAuthenticationError(535, b"local sink has no auth")

    _send_smtp_with_compatibility(
        smtp, SimpleNamespace(smtp_host=host), EmailMessage()
    )

    assert calls[0][0] is not None
    assert calls[1] == (None, True)
    assert len(calls) == (3 if auth_unsupported else 2)
    if auth_unsupported:
        assert calls[2] == (None, False)
