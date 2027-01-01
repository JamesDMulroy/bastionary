"""In-app feedback: FEEDBACK.SUBMIT and FEEDBACK.LIST, plus the single Alembic head."""
import hashlib
import pathlib
import re

import commands.feedback  # noqa: F401 - registers the commands
import models  # noqa: F401 - registers every table
import pytest
from commands.feedback import FeedbackSubmitParams
from commands.registry import registry
from database import Base
from middleware.command_rate_limiter import get_command_limit
from models.app import App
from models.feedback import Feedback
from services import feedback as feedback_svc
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from config import get_settings


@pytest.fixture
async def db(monkeypatch):
    monkeypatch.setattr(get_settings(), "feedback_notify_email", "")
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        session.add(App(name="Widget", slug="widget"))
        await session.flush()
        yield session
    await engine.dispose()


async def test_submit_and_list(db):
    notices = []
    out = await feedback_svc.submit_feedback(
        db, product_slug="widget", kind="issue", message="it broke with key KEY-123",
        product_key="KEY-123", client_ip="203.0.113.9", send_email=lambda **kw: notices.append(kw))
    assert out["received"] is True
    row = (await db.execute(select(Feedback))).scalar_one()
    assert row.key_hash == hashlib.sha256(b"KEY-123").hexdigest()
    assert row.ip_hash and "203.0.113.9" not in row.ip_hash
    assert "KEY-123" not in row.message and "[key removed]" in row.message
    assert notices == []  # no notify address set
    listed = await feedback_svc.list_feedback(db, product_slug="widget")
    assert [i["id"] for i in listed["items"]] == [row.id]


async def test_notice_redacts_key(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "feedback_notify_email", "ops@example.com")
    notices = []
    await feedback_svc.submit_feedback(db, product_slug="widget", kind="survey", rating=5,
                                       message="love it KEY-9", product_key="KEY-9",
                                       send_email=lambda **kw: notices.append(kw))
    assert len(notices) == 1 and "KEY-9" not in notices[0]["text"]
    assert "[key removed]" in notices[0]["text"]


async def test_unknown_app_and_bad_kind(db):
    got = await feedback_svc.submit_feedback(db, product_slug="nope", kind="issue", message="x")
    assert got["received"] is True  # same answer as a real app: slugs stay private
    assert (await db.scalar(select(func.count(Feedback.id)))) == 0
    with pytest.raises(feedback_svc.FeedbackError):
        await feedback_svc.submit_feedback(db, product_slug="widget", kind="rant", message="x")


def test_old_apps_license_key_field_still_accepted():
    old = FeedbackSubmitParams(product_slug="widget", kind="issue", license_key="K-1")
    new = FeedbackSubmitParams(product_slug="widget", kind="issue", product_key="K-1")
    assert old.model_dump()["product_key"] == new.model_dump()["product_key"] == "K-1"
    assert "license_key" not in old.model_dump()


def test_commands_registered_with_limits():
    submit, listing = registry.get("FEEDBACK.SUBMIT"), registry.get("FEEDBACK.LIST")
    assert submit is not None and submit.auth_required is False and submit.inject_client_ip is True
    assert listing is not None and listing.auth_required is True
    assert listing.permissions == ["sys.admin"]
    assert get_command_limit("FEEDBACK.SUBMIT") == (10, 3600)


def test_single_alembic_head():
    versions = pathlib.Path(__file__).resolve().parents[2] / "app" / "alembic" / "versions"
    revs, downs = set(), set()
    for f in versions.glob("*.py"):
        text = f.read_text(encoding="utf-8")
        rev = re.search(r'^revision[^=]*=\s*["\']([^"\']+)', text, re.MULTILINE)
        if rev:
            revs.add(rev.group(1))
        for d in re.findall(r'^down_revision[^=]*=\s*(.+)$', text, re.MULTILINE):
            downs.update(re.findall(r'["\']([^"\']+)["\']', d))
    heads = revs - downs
    assert heads == {"a917fa0a2026"}, f"expected one Alembic head, got {sorted(heads)}"


def test_audit_log_never_keeps_feedback_text():
    from services.audit import redact_params
    params = {"product_slug": "widget", "message": "my key is abcd", "product_key": "abcd"}
    out = redact_params(params, "FEEDBACK.SUBMIT")
    assert out["message"] == "***" and out["product_key"] == "***"
    assert redact_params({"message": "hi"}, "USER.UPDATE")["message"] == "hi"
