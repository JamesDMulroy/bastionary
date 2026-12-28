"""Multi-provider email abstraction — auto-registers all adapters."""

from services.email import (
    aws_ses_adapter,
    cloudflare_adapter,
    mailgun_adapter,
    postmark_adapter,
    resend_adapter,
    sendgrid_adapter,
    smtp_adapter,
)
