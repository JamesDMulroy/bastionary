"""Exercise packaged download routes in isolation from the root duplicates."""
import os
import subprocess
import sys
from datetime import UTC
from pathlib import Path

import pytest

CASES = [
    "issue_expired", "issue_boundary", "issue_inactive_product",
    "serve_expired", "serve_boundary", "serve_inactive_product",
    "valid_perpetual", "valid_future", "valid_aware_future",
    "issue_aware_expired", "ttl_ceiling", "link_expired",
    "serve_revoked", "serve_wrong_owner", "serve_wrong_product",
]


@pytest.mark.parametrize("case", CASES)
def test_packaged_download_guard(case):
    # A fresh interpreter prevents conftest's production-root imports from
    # accidentally testing routers/downloads.py or sharing SQLAlchemy metadata.
    result = subprocess.run(  # noqa: PLW1510 - the test reads returncode itself
        [sys.executable, str(Path(__file__).resolve()), case],
        capture_output=True, text=True, timeout=60,
        env={**os.environ, "BASTION_DEBUG": "true",
             "BASTION_DATABASE_URL": "sqlite+aiosqlite:///:memory:"},
    )
    assert result.returncode == 0, result.stdout + result.stderr


async def _exercise(case):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from unittest.mock import patch
    from urllib.parse import parse_qs, urlparse

    import httpx
    from database import Base, get_db
    from fastapi import FastAPI
    from middleware.auth import require_user
    from models.download_link_nonce import DownloadLinkNonce
    from models.license import License
    from models.product import Product
    from routers import downloads
    from services import download_links
    from sqlalchemy import func, select
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    packaged = Path(__file__).resolve().parents[2] / "app"
    assert Path(downloads.__file__).resolve() == packaged / "routers/downloads.py"
    assert Path(download_links.__file__).resolve() == packaged / "services/download_links.py"

    now = datetime(2030, 1, 1, tzinfo=UTC)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz) if tz else now.replace(tzinfo=None)

    settings = SimpleNamespace(
        app_url="https://downloads.example", jwt_secret="test-download-secret",
        download_s3_bucket="installers", download_s3_access_key_id="test-key",
        download_s3_secret_access_key="test-storage-secret",
        download_s3_region="us-east-1", download_s3_endpoint="",
        allow_public_download_url=False,
    )
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync: Base.metadata.create_all(
            sync, tables=[License.__table__, Product.__table__, DownloadLinkNonce.__table__]))
    async with maker() as db:
        db.add(License(id="lic", user_id="owner", app_id="app", key="key", key_hash="hash",
                       status="active"))
        db.add(Product(id="prod", app_id="app", name="Installer", slug="installer",
                       is_active=True, version="1.2.3",
                       download_filename="installer.zip", download_size_bytes=123,
                       download_url="s3://installers/installer.zip"))
        await db.commit()

    app = FastAPI()
    app.include_router(downloads.router, prefix="/api")

    async def session():
        async with maker() as db:
            yield db
            await db.commit()

    app.dependency_overrides[get_db] = session
    app.dependency_overrides[require_user] = lambda: SimpleNamespace(id="owner")

    async def change_eligibility():
        async with maker() as db:
            lic = await db.get(License, "lic")
            product = await db.get(Product, "prod")
            if "expired" in case or "boundary" in case:
                lic.expires_at = now.replace(tzinfo=None) - timedelta(
                    seconds=0 if "boundary" in case else 1)
            if "inactive_product" in case:
                product.is_active = False
            if case == "serve_revoked":
                lic.status = "revoked"
            if case == "serve_wrong_owner":
                lic.user_id = "other"
            if case == "serve_wrong_product":
                product.app_id = "other"
            if case in ("valid_future", "valid_aware_future"):
                lic.expires_at = now + timedelta(days=1)
            await db.commit()

    async def nonce_count():
        async with maker() as db:
            return await db.scalar(select(func.count()).select_from(DownloadLinkNonce))

    async def spent():
        async with maker() as db:
            return await db.scalar(select(DownloadLinkNonce.redemption_count))

    try:
        with patch.object(downloads, "datetime", Clock), \
             patch.object(downloads, "get_settings", return_value=settings), \
             patch.object(download_links.time, "time", return_value=int(now.timestamp())):
            # Check aware inputs directly too: SQLite reloads DateTime as naive UTC.
            if "aware" in case:
                offset = timezone(timedelta(hours=5))
                expiration = now + timedelta(seconds=-1 if "expired" in case else 1)
                assert downloads._license_expired(SimpleNamespace(
                    expires_at=expiration.astimezone(offset))) == ("expired" in case)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url=settings.app_url) as client:
                if case.startswith(("issue_", "valid_")):
                    await change_eligibility()
                if case == "ttl_ceiling":
                    denied = await client.get("/api/downloads/presign/lic?ttl_seconds=301")
                    assert denied.status_code == 422
                    assert await nonce_count() == 0
                issued = await client.get("/api/downloads/presign/lic")
                body = issued.json()
                if case.startswith("issue_"):
                    assert body["ok"] is False, body
                    assert body["error"]["code"] == (
                        "NOT_FOUND" if "product" in case else "LICENSE_INACTIVE")
                    assert "data" not in body
                    assert await nonce_count() == 0
                    return
                assert body["ok"] is True, body
                data = body["data"]
                assert data["expires_in"] == 300
                assert data["expires_at"] == int(now.timestamp()) + 300
                assert data["filename"] == "installer.zip"
                assert data["version"] == "1.2.3"
                assert data["size_bytes"] == 123
                assert await nonce_count() == 1
                assert await spent() == 0
                url = data["url"]
                assert parse_qs(urlparse(url).query)["n"]
                if case.startswith("serve_"):
                    await change_eligibility()
                if case == "link_expired":
                    now += timedelta(seconds=300)
                    download_links.time.time.return_value = int(now.timestamp())
                served = await client.get(url, follow_redirects=False)
                if case.startswith("serve_") or case == "link_expired":
                    expected = "LINK_EXPIRED" if case == "link_expired" else (
                        "NOT_FOUND" if "product" in case else "LICENSE_INACTIVE")
                    assert served.status_code == (404 if expected == "NOT_FOUND" else 403)
                    assert served.json()["error"]["code"] == expected
                    assert "location" not in served.headers
                    assert await spent() == 0  # rejected redemption rolls back
                    return
                assert served.status_code == 302, served.text
                target = urlparse(served.headers["location"])
                assert target.hostname == "installers.s3.us-east-1.amazonaws.com"
                assert target.path == "/installer.zip"
                assert parse_qs(target.query)["X-Amz-Expires"] == ["300"]
                assert served.headers["cache-control"] == "no-store"
                assert served.headers["referrer-policy"] == "no-referrer"
                assert await spent() == 1
                replay = await client.get(url, follow_redirects=False)
                assert replay.status_code == 403
                assert replay.json()["error"]["code"] == "LINK_REPLAYED"
                assert await spent() == 1
    finally:
        await engine.dispose()


if __name__ == "__main__":
    import asyncio

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))
    asyncio.run(_exercise(sys.argv[1]))
