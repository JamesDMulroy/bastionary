"""Multi-provider email abstraction — auto-registers all adapters."""

from services.email import (
    sendgrid_adapter,
    postmark_adapter,
    mailgun_adapter,
    aws_ses_adapter,
    resend_adapter,
    smtp_adapter,
    cloudflare_adapter,
)  # noqa: F401
