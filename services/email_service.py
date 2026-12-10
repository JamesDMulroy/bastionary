"""Template-backed SMTP email service."""

from __future__ import annotations

import asyncio
import logging
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from config import get_settings

logger = logging.getLogger("bastion.email")

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "emails"
_PLACEHOLDER_RE = re.compile(r"{{\s*([a-zA-Z0-9_]+)\s*}}")
_SUBJECTS = {
    "welcome": "Welcome to Bastionary",
    "password_reset": "Reset your Bastionary password",
    "magic_link": "Your sign-in link for Bastionary",
    "mfa_enrolled": "Two-factor authentication enabled on your account",
    "trial_expiring": "Your Bastionary trial ends soon",
}
_FILENAMES = {
    "welcome": "welcome.html",
    "password_reset": "password-reset.html",
    "magic_link": "magic-link.html",
    "mfa_enrolled": "mfa-enrolled.html",
    "trial_expiring": "trial-expiring.html",
}


def _send_via_smtp(
    settings,
    message: EmailMessage,
    tls_context: ssl.SSLContext | None,
    *,
    use_auth: bool = True,
) -> None:
    # Port 465 is implicit TLS: the handshake comes before any SMTP command, so
    # a plain connection there never gets a banner and STARTTLS cannot work.
    implicit_tls = settings.smtp_port == 465 and tls_context is not None
    if implicit_tls:
        connection = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=30, context=tls_context
        )
    else:
        connection = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30)
    with connection as server:
        server.ehlo()
        if tls_context is not None and not implicit_tls:
            server.starttls(context=tls_context)
            server.ehlo()
        if use_auth and settings.smtp_user and settings.smtp_password:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)


def render_template(template_name: str, context: dict[str, Any] | None = None) -> str:
    filename = _FILENAMES.get(template_name, template_name)
    template_path = _TEMPLATE_DIR / filename
    if not template_path.exists():
        raise FileNotFoundError(f"Email template not found: {template_path}")

    html = template_path.read_text(encoding="utf-8")
    values = {key: str(value) for key, value in (context or {}).items()}
    return _PLACEHOLDER_RE.sub(lambda match: values.get(match.group(1), match.group(0)), html)


def send_email_sync(to: str, subject: str, html_body: str) -> bool:
    """
    Provider-aware sync send. Same routing logic as `send_email()` async
    counterpart: honors `BASTION_EMAIL_PROVIDER`. Sync callers (legacy
    welcome/password-reset/MFA paths via email_sender.py) get the same
    Resend routing as async callers.
    """
    settings = get_settings()
    provider = (getattr(settings, "email_provider", None) or "smtp").lower()
    if provider != "smtp":
        try:
            from services.email.router import send_email as router_send
            # router_send is async; bridge from sync via asyncio.run on a
            # fresh loop. Safe because send_email_sync is itself called from
            # threadpools (asyncio.to_thread, BackgroundTasks) — never from
            # an already-running event loop.
            try:
                running = asyncio.get_running_loop()
            except RuntimeError:
                running = None
            if running is None:
                result = asyncio.run(router_send(
                    to=to, subject=subject, html=html_body, text=None,
                    provider=provider,
                ))
            else:
                # Already inside an event loop — schedule and block.
                fut = asyncio.run_coroutine_threadsafe(
                    router_send(to=to, subject=subject, html=html_body,
                                text=None, provider=provider),
                    running,
                )
                result = fut.result(timeout=20)
            if result.success:
                logger.info(
                    "email_sent_via_provider to=%s subject=%r provider=%s id=%s",
                    to, subject, provider, result.message_id,
                )
                return True
            logger.warning(
                "email_provider_failed to=%s subject=%r provider=%s err=%s — falling back to SMTP",
                to, subject, provider, result.error,
            )
        except Exception as e:
            logger.warning(
                "email_provider_exception to=%s subject=%r provider=%s err=%s — falling back to SMTP",
                to, subject, provider, e,
            )
    # SMTP fallback path (original implementation)
    message = EmailMessage()
    message["From"] = settings.email_from or settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content("This message requires an HTML-capable email client.")
    message.add_alternative(html_body, subtype="html")

    try:
        try:
            _send_via_smtp(settings, message, ssl.create_default_context())
        except smtplib.SMTPAuthenticationError:
            if settings.smtp_host not in {"localhost", "127.0.0.1"}:
                raise
            logger.warning(
                "smtp_auth_failed_retry_without_login host=%s port=%s",
                settings.smtp_host,
                settings.smtp_port,
            )
            _send_via_smtp(settings, message, ssl.create_default_context(), use_auth=False)
        except ssl.SSLCertVerificationError:
            if settings.smtp_host not in {"localhost", "127.0.0.1"}:
                raise
            insecure_context = ssl.create_default_context()
            insecure_context.check_hostname = False
            insecure_context.verify_mode = ssl.CERT_NONE
            logger.warning(
                "smtp_starttls_insecure_retry host=%s port=%s",
                settings.smtp_host,
                settings.smtp_port,
            )
            try:
                _send_via_smtp(settings, message, insecure_context)
            except smtplib.SMTPAuthenticationError:
                logger.warning(
                    "smtp_auth_failed_retry_without_login host=%s port=%s",
                    settings.smtp_host,
                    settings.smtp_port,
                )
                _send_via_smtp(settings, message, insecure_context, use_auth=False)
        except smtplib.SMTPNotSupportedError:
            logger.info(
                "smtp_starttls_not_supported host=%s port=%s",
                settings.smtp_host,
                settings.smtp_port,
            )
            # Off this machine a missing STARTTLS may be a stripped EHLO:
            # never fall back to sending the password and the mail in clear.
            if settings.smtp_host not in {"localhost", "127.0.0.1", "::1"}:
                raise
            try:
                _send_via_smtp(settings, message, None)
            except smtplib.SMTPAuthenticationError:
                if settings.smtp_host not in {"localhost", "127.0.0.1"}:
                    raise
                logger.warning(
                    "smtp_auth_failed_retry_without_login host=%s port=%s",
                    settings.smtp_host,
                    settings.smtp_port,
                )
                _send_via_smtp(settings, message, None, use_auth=False)
        logger.info("email_sent to=%s subject=%r", to, subject)
        return True
    except Exception:
        logger.exception("email_send_failed to=%s subject=%r", to, subject)
        return False


async def send_email(to: str, subject: str, html_body: str) -> bool:
    """
    Provider-aware send. Honors `BASTION_EMAIL_PROVIDER` (default `smtp`):
    routes through `services.email.router` when set to `resend|sendgrid|
    postmark|mailgun|aws_ses`, falls back to direct SMTP otherwise.

    All callers in this module (contact form, welcome, password reset, magic
    link, billing, MFA, trial-expiring) flow through this function — so
    flipping the provider switch in .env is enough to migrate every email
    pathway in one go.
    """
    settings = get_settings()
    provider = (getattr(settings, "email_provider", None) or "smtp").lower()
    if provider != "smtp":
        try:
            from services.email.router import send_email as router_send
            result = await router_send(
                to=to, subject=subject, html=html_body, text=None,
                provider=provider,
            )
            if result.success:
                logger.info(
                    "email_sent_via_provider to=%s subject=%r provider=%s id=%s",
                    to, subject, provider, result.message_id,
                )
                return True
            logger.warning(
                "email_provider_failed to=%s subject=%r provider=%s err=%s — falling back to SMTP",
                to, subject, provider, result.error,
            )
        except Exception as e:
            logger.warning(
                "email_provider_exception to=%s subject=%r provider=%s err=%s — falling back to SMTP",
                to, subject, provider, e,
            )
    return await asyncio.to_thread(send_email_sync, to, subject, html_body)


def send_template_email_sync(
    template_name: str,
    to: str,
    context: dict[str, Any] | None = None,
    subject: str | None = None,
) -> bool:
    html_body = render_template(template_name, context)
    return send_email_sync(to, subject or _SUBJECTS.get(template_name, "Bastionary notification"), html_body)


async def send_template_email(
    template_name: str,
    to: str,
    context: dict[str, Any] | None = None,
    subject: str | None = None,
) -> bool:
    html_body = render_template(template_name, context)
    return await send_email(to, subject or _SUBJECTS.get(template_name, "Bastionary notification"), html_body)


async def send_welcome_email(to: str) -> bool:
    return await send_template_email("welcome", to)


async def send_password_reset_email(to: str, reset_url: str) -> bool:
    return await send_template_email("password_reset", to, {"reset_url": reset_url})


async def send_magic_link_email(to: str, magic_link_url: str) -> bool:
    return await send_template_email("magic_link", to, {"magic_link_url": magic_link_url})


async def send_mfa_enrolled_email(to: str) -> bool:
    return await send_template_email("mfa_enrolled", to)


async def send_trial_expiring_email(to: str, expiry_date: str) -> bool:
    return await send_template_email("trial_expiring", to, {"expiry_date": expiry_date})


async def send_contact_confirmation_email(to: str, name: str) -> bool:
    html_body = (
        "<html><body style=\"font-family:Arial,sans-serif\">"
        f"<h2>Thanks, {name}</h2>"
        "<p>We received your message and will reply as soon as possible.</p>"
        "<p>Bastionary support</p>"
        "</body></html>"
    )
    return await send_email(to, "We received your Bastionary message", html_body)


async def send_contact_notification_email(
    *,
    sender_name: str,
    sender_email: str,
    subject: str,
    message: str,
) -> bool:
    html_body = (
        "<html><body style=\"font-family:Arial,sans-serif\">"
        "<h2>New contact form submission</h2>"
        f"<p><strong>Name:</strong> {sender_name}</p>"
        f"<p><strong>Email:</strong> {sender_email}</p>"
        f"<p><strong>Subject:</strong> {subject or 'General inquiry'}</p>"
        f"<p><strong>Message:</strong><br>{message}</p>"
        "</body></html>"
    )
    recipient = os.environ.get("BASTION_CONTACT_NOTIFY_TO", "admin@example.com")
    return await send_email(recipient, "New Bastionary contact form message", html_body)
