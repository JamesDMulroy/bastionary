import ast
from pathlib import Path

import pytest

from strip_billing import StripError, genericise, repair_alembic, scan, strip, strip_python

DEFINITIONS = '''from commands.registry import registry
from schemas.stripe import StripeCheckoutParams
from schemas.license import LicenseGetParams
import services.stripe as stripe_svc
import services.license as license_svc


async def _require_license_owner(db, user, license_id):
    return await license_svc.get_license(db, license_id)


async def license_get(db, user, **params):
    return await _require_license_owner(db, user, params["license_id"])


async def stripe_checkout(db, user, **params):
    return await stripe_svc.create_checkout_session(db, user_id=user.id)


async def license_checkout_seat(db, user, **params):
    return {"ok": True}


async def refund_helper(db, user, **params):
    from services.payments.router import get_provider
    return get_provider(None)


def register_all_commands():
    registry.register("LICENSE.GET", license_get, LicenseGetParams, auth_required=True)
    registry.register("STRIPE.CHECKOUT", stripe_checkout, StripeCheckoutParams, auth_required=True)


register_all_commands()
registry.register("LICENSE.CHECKOUT_SEAT", license_checkout_seat, None, auth_required=True)
registry.register("PAYMENT.REFUND", refund_helper, None, auth_required=True)
'''


def test_definitions_handlers_and_registrations_removed():
    log = []
    out = strip_python("app/commands/definitions.py", DEFINITIONS, log)
    ast.parse(out)
    assert "stripe" not in out.lower()
    assert "PAYMENT." not in out and "refund_helper" not in out
    for kept in ("_require_license_owner", "LICENSE.GET", "LICENSE.CHECKOUT_SEAT",
                 "license_checkout_seat", "register_all_commands()"):
        assert kept in out
    assert any("registers STRIPE.CHECKOUT" in line for line in log)


def test_import_lists_and_router_tuples_lose_only_billing_names():
    src = '''from routers import (
    auth, billing, license,
    # SSO
    oidc, stripe,
)
from routers import seats as seats_router, security_tools as security_tools_router

ROUTERS = (
    # Core
    auth, license, billing,
    oidc, stripe,
    seats_router, security_tools_router,
)
'''
    out = strip_python("app/main.py", src, [])
    ast.parse(out)
    assert "billing" not in out and "stripe" not in out and "seats" not in out
    assert "    # SSO\n" in out and "    # Core\n" in out
    assert "auth, license," in out and "security_tools as security_tools_router" in out
    assert "oidc," in out


def test_literals_drop_billing_keys_with_their_comments():
    src = '''LIMITS = {
    "AUTH.LOGIN": (5, 60),       # login
    "PAYMENT.CHARGE": (1, 60),   # 1 charge per minute
    "EXPORT.USERS": (2, 60),     # export
}
SENSITIVE = {"password", "checkout_session_id", "token"}
'''
    out = strip_python("app/middleware/limits.py", src, [])
    ast.parse(out)
    assert "PAYMENT" not in out and "charge" not in out and "checkout" not in out
    assert '"AUTH.LOGIN"' in out and '"EXPORT.USERS"' in out and '"token"' in out


def test_protected_function_is_never_dropped_silently():
    src = '''async def lifespan(app):
    from services.payments.router import list_providers
    return list_providers()
'''
    with pytest.raises(StripError):
        strip_python("app/main.py", src, [])


def _tree(base: Path) -> Path:
    dest = base / "export"
    for rel, text in {
        "app/main.py": "from routers import auth, billing\nROUTERS = (auth, billing)\n",
        "app/routers/auth.py": "router = None\n",
        "app/routers/billing.py": "import stripe\nrouter = None\n",
        "app/services/subscription_lifecycle.test.py": "x = 1\n",
        "app/config.py": ('class Settings:\n    jwt_secret: str = ""\n\n'
                          '    # Stripe\n    stripe_secret_key: str = ""\n'
                          '    stripe_webhook_secret: str = ""\n\n    debug: bool = False\n'),
        "app/requirements.txt": "fastapi\nstripe>=8.0.0\n",
    }.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return dest


def test_strip_end_to_end_leaves_a_clean_scan(tmp_path):
    dest = _tree(tmp_path)
    assert scan(dest)  # the planted billing code is found before the strip
    log, problems = strip(dest)
    assert problems == []
    assert not (dest / "app/routers/billing.py").exists()
    assert not (dest / "app/services/subscription_lifecycle.test.py").exists()
    assert (dest / "app/main.py").read_text(encoding="utf-8") == "from routers import auth\nROUTERS = (auth)\n"
    config = (dest / "app/config.py").read_text(encoding="utf-8")
    assert "stripe" not in config and "debug: bool" in config and "\n\n\n" not in config
    assert (dest / "app/requirements.txt").read_text(encoding="utf-8") == "fastapi\n"
    assert scan(dest) == []


def test_scan_reports_a_reintroduced_reference(tmp_path):
    dest = _tree(tmp_path)
    strip(dest)
    (dest / "app/routers/auth.py").write_text("# TODO: Stripe checkout\n", encoding="utf-8")
    hits = scan(dest)
    assert len(hits) == 1 and hits[0].startswith("app/routers/auth.py:1:")


def _migration(folder: Path, name: str, rev: str, down, body: str = "pass") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    down_txt = repr(down)
    (folder / name).write_text(
        f'"""{name}"""\nrevision: str = "{rev}"\ndown_revision = {down_txt}\n\n\ndef upgrade():\n    {body}\n',
        encoding="utf-8")


def test_alembic_chain_restored_with_noop_for_payment_revision(tmp_path):
    dest = tmp_path / "export"
    src = tmp_path / "src"
    versions = dest / "app/alembic/versions"
    _migration(versions, "aaa_initial.py", "aaa", None)
    _migration(versions, "ddd_later.py", "ddd", "ccc")
    src_versions = src / "app/alembic/versions"
    _migration(src_versions, "bbb_index.py", "bbb", "aaa", "op.create_index('ix', 'users', ['email'])")
    _migration(src_versions, "ccc_add_payment_columns.py", "ccc", "bbb",
               "op.add_column('licenses', sa.Column('stripe_customer_id'))")
    log = []
    assert repair_alembic(dest, src, log) == []
    assert (versions / "bbb_index.py").exists()
    noop = (versions / "ccc_noop_placeholder.py").read_text(encoding="utf-8")
    assert 'revision: str = "ccc"' in noop and "'bbb'" in noop and "stripe" not in noop
    ast.parse(noop)
    assert log[-1].endswith("heads ['ddd']")


def test_alembic_reports_revision_that_exists_nowhere(tmp_path):
    dest = tmp_path / "export"
    _migration(dest / "app/alembic/versions", "ddd_later.py", "ddd", "zzz")
    problems = repair_alembic(dest, None, [])
    assert problems and "zzz" in problems[0]


def test_genericise_rewrites_addresses_idempotently_and_checks_tree(tmp_path):
    dest = tmp_path / "export"
    samples = {
        "app/config.py": 'app_url: str = "https://app.bastionary.com"\nsmtp_from: str = "noreply@bastionary.com"\n',
        "app/routers/resend_webhook.py": 'FROM = "noreply@bastionary.com"\nTO = "support@bastionary.com"\n',
        "app/services/email_service.py": ('recipient = os.environ.get("BASTION_CONTACT_NOTIFY_TO", "james@summitflux.com").strip()\n'
                                          'if not recipient:\n'
                                          '    logger.info("contact form message received; BASTION_CONTACT_NOTIFY_TO is not set, so no notification was sent")\n'
                                          '    return False\n'),
        "app/static/robots.txt": 'User-agent: *\nSitemap: https://app.bastionary.com/sitemap.xml\n',
    }
    for rel, value in samples.items():
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    genericise(dest)
    after_first = {rel: (dest / rel).read_text(encoding="utf-8") for rel in samples}
    assert '"http://localhost:8400"' in after_first["app/config.py"]
    assert '"noreply@example.com"' in after_first["app/config.py"]
    assert "noreply@example.com" in after_first["app/routers/resend_webhook.py"]
    assert "support@example.com" in after_first["app/routers/resend_webhook.py"]
    assert 'BASTION_CONTACT_NOTIFY_TO", ""' in after_first["app/services/email_service.py"]
    assert "if not recipient:" in after_first["app/services/email_service.py"]
    assert "Sitemap:" not in after_first["app/static/robots.txt"]
    genericise(dest)
    assert {rel: (dest / rel).read_text(encoding="utf-8") for rel in samples} == after_first
    planted = dest / "app/extra.py"
    planted.write_text("CONTACT = 'james@summitflux.com'\n", encoding="utf-8")
    with pytest.raises(StripError, match=r"app/extra.py:1"):
        genericise(dest)
