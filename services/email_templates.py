"""HTML email templates for transactional emails."""

TEMPLATES = {
    "welcome": {
        "subject": "Welcome to {app_name}!",
        "body": """<h2>Welcome, {name}!</h2>
<p>Your account on <strong>{app_name}</strong> has been created.</p>
<p>Get started by exploring your dashboard:</p>
<p><a href="{dashboard_url}" style="background:#2563eb;color:#fff;padding:10px 24px;
border-radius:6px;text-decoration:none;display:inline-block">Go to Dashboard</a></p>
<p style="color:#6b7280;font-size:13px">If you didn't create this account, ignore this email.</p>""",
    },
    "password_reset": {
        "subject": "Password Reset Request",
        "body": """<h2>Password Reset</h2>
<p>We received a request to reset your password. Click below to choose a new one:</p>
<p><a href="{reset_url}" style="background:#2563eb;color:#fff;padding:10px 24px;
border-radius:6px;text-decoration:none;display:inline-block">Reset Password</a></p>
<p style="color:#6b7280;font-size:13px">This link expires in {expires_minutes} minutes.
If you didn't request this, no action is needed.</p>""",
    },
    "email_verification": {
        "subject": "Verify Your Email",
        "body": """<h2>Email Verification</h2>
<p>Please verify your email address by clicking the link below:</p>
<p><a href="{verify_url}" style="background:#2563eb;color:#fff;padding:10px 24px;
border-radius:6px;text-decoration:none;display:inline-block">Verify Email</a></p>
<p style="color:#6b7280;font-size:13px">This link expires in {expires_minutes} minutes.</p>""",
    },
    "mfa_setup": {
        "subject": "MFA Has Been Enabled",
        "body": """<h2>Multi-Factor Authentication Enabled</h2>
<p>MFA was successfully configured for your account <strong>{email}</strong>.</p>
<p>Your backup codes have been generated. Store them securely — they cannot be retrieved later.</p>
<p style="color:#6b7280;font-size:13px">If you did not enable MFA, secure your account immediately
by resetting your password.</p>""",
    },
    "license_activation": {
        "subject": "License Activated — {product_name}",
        "body": """<h2>License Activated</h2>
<p>Your license for <strong>{product_name}</strong> is now active.</p>
<table style="border-collapse:collapse;margin:12px 0">
<tr><td style="padding:4px 12px;color:#6b7280">Key</td><td style="padding:4px 12px"><code>{license_key}</code></td></tr>
<tr><td style="padding:4px 12px;color:#6b7280">Plan</td><td style="padding:4px 12px">{plan}</td></tr>
<tr><td style="padding:4px 12px;color:#6b7280">Expires</td><td style="padding:4px 12px">{expires_at}</td></tr>
</table>
<p style="color:#6b7280;font-size:13px">Manage your license at <a href="{portal_url}">{portal_url}</a>.</p>""",
    },
    "team_invite": {
        "subject": "You've been invited to {team_name}",
        "body": """<h2>Team Invitation</h2>
<p><strong>{inviter_name}</strong> has invited you to join <strong>{team_name}</strong> as a <strong>{role}</strong>.</p>
<p><a href="{invite_url}" style="background:#2563eb;color:#fff;padding:10px 24px;
border-radius:6px;text-decoration:none;display:inline-block">Accept Invitation</a></p>
<p style="color:#6b7280;font-size:13px">This invitation expires in 7 days. If you weren't expecting this, ignore this email.</p>""",
    },
    "email_otp": {
        "subject": "Your One-Time Passcode",
        "body": """<h2>One-Time Passcode</h2>
<p>Use the code below to sign in. It expires in <strong>{expires_minutes} minutes</strong>.</p>
<p style="font-size:36px;font-weight:700;letter-spacing:8px;text-align:center;
margin:24px 0;color:#1d4ed8">{code}</p>
<p style="color:#6b7280;font-size:13px">If you didn't request this code, you can safely ignore this email.</p>""",
    },
}

WRAPPER = """<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,
'Segoe UI',Roboto,sans-serif">
<div style="max-width:560px;margin:32px auto;background:#fff;border-radius:8px;
padding:32px;box-shadow:0 1px 3px rgba(0,0,0,.1)">{content}
<hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">
<p style="color:#9ca3af;font-size:12px;text-align:center">&copy; {year} {app_name}</p>
</div></body></html>"""


class _SafeFormatDict(dict):
    """Dict subclass that returns the placeholder key itself for missing keys in format_map."""
    def __missing__(self, key: str) -> str:
        return f"{{{key}}}"


def render_template(name: str, context: dict) -> str:
    """Render a named email template with the given context dict. Returns full HTML string."""
    from datetime import datetime

    if name not in TEMPLATES:
        raise ValueError(f"Unknown email template: {name}")

    tpl = TEMPLATES[name]
    ctx = _SafeFormatDict({"app_name": "Bastionary", "year": datetime.now().year, **context})
    body = tpl["body"].format_map(ctx)
    return WRAPPER.format(content=body, year=ctx["year"], app_name=ctx["app_name"])
