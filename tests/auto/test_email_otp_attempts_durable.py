"""Wrong email-OTP codes must count even after the /execute rollback.

routers/execute.py rolls the request session back on any BastionError, so an
attempt counter written on the request session was discarded and the 6-digit
code could be guessed without ever reaching MAX_ATTEMPTS.
"""
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import database
from database import Base
from models.email_otp import EmailOTPCode
from services import email_otp
from utils.errors import AuthError


@pytest.fixture
async def sessions(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'otp.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(database, "async_session", maker)
    yield maker
    await engine.dispose()


async def _issue(maker, email):
    async with maker() as db:
        code = await email_otp.create_otp(db, email)
        await db.commit()
    return code


async def _attempts(maker, email):
    async with maker() as db:
        return (await db.execute(select(EmailOTPCode.attempts).where(EmailOTPCode.email == email))).scalar_one()


async def _wrong_then_rollback(maker, email, code):
    async with maker() as db:
        with pytest.raises(AuthError):
            await email_otp.verify_otp(db, email, code)
        await db.rollback()  # what routers/execute.py does on BastionError


@pytest.mark.asyncio
async def test_wrong_code_attempt_survives_request_rollback(sessions):
    code = await _issue(sessions, "otp@example.com")
    wrong = "000000" if code != "000000" else "111111"
    await _wrong_then_rollback(sessions, "otp@example.com", wrong)
    assert await _attempts(sessions, "otp@example.com") == 1


@pytest.mark.asyncio
async def test_code_locks_after_max_attempts_despite_rollbacks(sessions):
    code = await _issue(sessions, "lock@example.com")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(email_otp.MAX_ATTEMPTS):
        await _wrong_then_rollback(sessions, "lock@example.com", wrong)
    async with sessions() as db:
        with pytest.raises(AuthError):
            await email_otp.verify_otp(db, "lock@example.com", code)
