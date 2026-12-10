"""Legacy sync wrappers over services.email_service."""

from __future__ import annotations

from config import get_settings
from services.email_service import send_email_sync, send_template_email_sync


def send_raw(to: str, subject: str, html_body: str) -> bool:
    return send_email_sync(to, subject, html_body)


def send_template(template_name: str, to: str, context: dict) -> bool:
    return send_template_email_sync(template_name, to, context)


def send_welcome(to: str, name: str, dashboard_url: str | None = None) -> bool:
    # P2.12: never hardcode the app URL — derive from settings.app_url
    if dashboard_url is None:
        dashboard_url = f"{get_settings().app_url}/admin"
    return send_template("welcome", to, {})


def send_password_reset(to: str, reset_url: str, expires_minutes: int = 30) -> bool:
    return send_template("password_reset", to, {"reset_url": reset_url})


def send_email_verification(to: str, verify_url: str, expires_minutes: int = 60) -> bool:
    html_body = (
        "<html><body style=\"font-family:Arial,sans-serif\">"
        "<h2>Verify your email</h2>"
        f"<p>Click <a href=\"{verify_url}\">this link</a> to verify your email address.</p>"
        f"<p>This link expires in {expires_minutes} minutes.</p>"
        "</body></html>"
    )
    return send_raw(to, "Verify your Bastionary email", html_body)


def send_mfa_setup(to: str) -> bool:
    return send_template("mfa_enrolled", to, {})


def send_test_email(to: str, subject: str | None = None, body: str | None = None) -> dict:
    settings = get_settings()
    subject = subject or "Bastionary SMTP test"
    body = body or (
        "<p>This is a test email from Bastionary.</p>"
        "<p>If you received this, your SMTP configuration is working.</p>"
    )
    sent = send_raw(to, subject, body)
    return {
        "to": to,
        "subject": subject,
        "host": settings.smtp_host,
        "port": settings.smtp_port,
        "from_addr": settings.smtp_from,
        "sent": sent,
    }


def send_otp_email(to: str, code: str, expires_minutes: int = 10) -> bool:
    html_body = (
        "<html><body style=\"font-family:Arial,sans-serif\">"
        "<h2>Your one-time passcode</h2>"
        f"<p>Use <strong>{code}</strong> to sign in. It expires in {expires_minutes} minutes.</p>"
        "</body></html>"
    )
    return send_raw(to, "Your Bastionary one-time passcode", html_body)


def send_team_invite(
    to: str,
    team_name: str,
    inviter_name: str,
    invite_url: str,
    role: str = "member",
) -> bool:
    html_body = (
        "<html><body style=\"font-family:Arial,sans-serif\">"
        "<h2>Team invitation</h2>"
        f"<p>{inviter_name} invited you to join {team_name} as {role}.</p>"
        f"<p><a href=\"{invite_url}\">Accept invitation</a></p>"
        "</body></html>"
    )
    return send_raw(to, f"You've been invited to {team_name}", html_body)
