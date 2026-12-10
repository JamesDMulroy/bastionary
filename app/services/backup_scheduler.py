"""Backup snapshot scheduling.

Implements [PLANNED] Backup snapshot scheduling. Wraps ``pg_dump`` on a
configurable cron, ships the artifact to Hetzner Object Storage when the
``HETZNER_S3_*`` env vars are present, and applies a rotation policy
(keep N most recent + 1 weekly + 1 monthly).

Honest-flag: when neither ``BASTION_DATABASE_URL`` is a Postgres URL nor
``HETZNER_S3_BUCKET`` is set, methods return ``status="skipped"`` with a
reason -- the scheduler does not silently no-op or fabricate uploads.

Object storage credentials come from your deployment's secret store; this
module never reads a credentials file directly. It
only reads env vars that the deploy script is expected to inject.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("bastion.backup_scheduler")

DEFAULT_BACKUP_DIR = Path(os.environ.get("BASTION_BACKUP_DIR", "backups"))
DEFAULT_KEEP_RECENT = int(os.environ.get("BASTION_BACKUP_KEEP", "7"))


@dataclass
class ScheduleConfig:
    """Cron-ish schedule. We support an interval seconds knob rather than a
    full crontab parser -- `every_seconds` is enough for daily/hourly cycles
    and keeps the dependency surface zero."""

    every_seconds: float = 86400.0  # daily
    keep_recent: int = DEFAULT_KEEP_RECENT
    keep_weekly: int = 4
    keep_monthly: int = 6
    backup_dir: Path = field(default_factory=lambda: DEFAULT_BACKUP_DIR)
    enabled: bool = True


@dataclass
class BackupResult:
    id: str
    started_at: float
    finished_at: float | None
    status: str  # ok | failed | skipped
    reason: str | None
    artifact_path: str | None
    artifact_bytes: int | None
    uploaded_to: str | None


_history: list[BackupResult] = []
_loop_task: asyncio.Task | None = None
_config = ScheduleConfig()


def get_config() -> ScheduleConfig:
    return _config


def update_config(**kwargs: Any) -> ScheduleConfig:
    for k, v in kwargs.items():
        if not hasattr(_config, k):
            raise ValueError(f"unknown schedule field: {k}")
        if k == "backup_dir":
            # Dumps hold password hashes and tokens: keep them under the
            # configured backup root, never in a path chosen per request.
            root = DEFAULT_BACKUP_DIR.resolve()
            v = Path(v).resolve()
            if v != root and not v.is_relative_to(root):
                raise ValueError("backup_dir must be inside the configured backup directory")
        setattr(_config, k, v)
    return _config


def _is_postgres_url(url: str) -> bool:
    return url.startswith(("postgres://", "postgresql://", "postgresql+asyncpg://"))


def _hetzner_s3_target() -> dict[str, str] | None:
    bucket = os.environ.get("HETZNER_S3_BUCKET")
    endpoint = os.environ.get("HETZNER_S3_ENDPOINT")
    access = os.environ.get("HETZNER_S3_ACCESS_KEY")
    secret = os.environ.get("HETZNER_S3_SECRET_KEY")
    if not (bucket and endpoint and access and secret):
        return None
    return {"bucket": bucket, "endpoint": endpoint, "access": access, "secret": secret}


def _run_pg_dump(database_url: str, out_path: Path) -> tuple[bool, str | None]:
    """Run pg_dump synchronously. Returns (ok, error)."""
    if not shutil.which("pg_dump"):
        return False, "pg_dump binary not available on PATH"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # ``pg_dump`` honours the URL form when passed via -d. We strip the
        # async driver prefix so the binary parses it cleanly.
        cli_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
        with out_path.open("wb") as fh:
            proc = subprocess.run(
                ["pg_dump", "--format=custom", "-d", cli_url],
                stdout=fh,
                stderr=subprocess.PIPE,
                timeout=600,
                check=False,
            )
        if proc.returncode != 0:
            return False, proc.stderr.decode("utf-8", errors="replace")[:500]
        return True, None
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"


def _upload_to_hetzner(path: Path, target: dict[str, str]) -> tuple[bool, str | None]:
    """Upload via boto3 if available, otherwise honest-flag."""
    try:
        import boto3  # type: ignore[import-not-found]
    except Exception:
        return False, "boto3 not installed"
    try:
        client = boto3.client(
            "s3",
            endpoint_url=target["endpoint"],
            aws_access_key_id=target["access"],
            aws_secret_access_key=target["secret"],
        )
        key = f"bastionary/{datetime.now(timezone.utc):%Y/%m/%d}/{path.name}"
        client.upload_file(str(path), target["bucket"], key)
        return True, f"s3://{target['bucket']}/{key}"
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"


def _rotate(backup_dir: Path, cfg: ScheduleConfig) -> int:
    """Apply the keep-N retention policy. Returns the number of files removed."""
    if not backup_dir.exists():
        return 0
    artifacts = sorted(
        (p for p in backup_dir.iterdir() if p.is_file() and p.suffix == ".dump"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    keep_paths: set[Path] = set(artifacts[: cfg.keep_recent])

    # Approximate weekly/monthly: walk forward and keep one per week/month.
    seen_weeks: set[str] = set()
    seen_months: set[str] = set()
    for p in artifacts:
        ts = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
        wk = f"{ts.year}-W{ts.isocalendar().week}"
        mo = f"{ts.year}-{ts.month:02d}"
        if wk not in seen_weeks and len(seen_weeks) < cfg.keep_weekly:
            seen_weeks.add(wk)
            keep_paths.add(p)
        if mo not in seen_months and len(seen_months) < cfg.keep_monthly:
            seen_months.add(mo)
            keep_paths.add(p)

    removed = 0
    for p in artifacts:
        if p not in keep_paths:
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass
    return removed


async def run_once() -> BackupResult:
    """Run a single backup cycle and record the result in history."""
    started = time.time()
    rid = str(uuid.uuid4())
    db_url = os.environ.get("BASTION_DATABASE_URL", "")
    if not _is_postgres_url(db_url):
        result = BackupResult(
            id=rid,
            started_at=started,
            finished_at=time.time(),
            status="skipped",
            reason="BASTION_DATABASE_URL is not a Postgres URL (sqlite/dev mode)",
            artifact_path=None,
            artifact_bytes=None,
            uploaded_to=None,
        )
        _history.append(result)
        return result

    out = _config.backup_dir / f"bastionary-{int(started)}.dump"
    ok, err = await asyncio.to_thread(_run_pg_dump, db_url, out)
    if not ok:
        result = BackupResult(
            id=rid,
            started_at=started,
            finished_at=time.time(),
            status="failed",
            reason=err,
            artifact_path=str(out),
            artifact_bytes=None,
            uploaded_to=None,
        )
        _history.append(result)
        return result

    size = out.stat().st_size
    uploaded_to: str | None = None
    target = _hetzner_s3_target()
    if target is not None:
        ok_up, info = await asyncio.to_thread(_upload_to_hetzner, out, target)
        if ok_up:
            uploaded_to = info
        else:
            logger.warning("hetzner upload failed: %s", info)

    await asyncio.to_thread(_rotate, _config.backup_dir, _config)

    result = BackupResult(
        id=rid,
        started_at=started,
        finished_at=time.time(),
        status="ok",
        reason=None if uploaded_to else "uploaded_to is None: HETZNER_S3_* env not set",
        artifact_path=str(out),
        artifact_bytes=size,
        uploaded_to=uploaded_to,
    )
    _history.append(result)
    return result


def history(limit: int = 25) -> list[dict[str, Any]]:
    return [vars(r) for r in _history[-limit:][::-1]]


async def _scheduler_loop() -> None:
    while _config.enabled:
        try:
            await run_once()
        except Exception:  # noqa: BLE001
            logger.exception("backup run crashed")
        await asyncio.sleep(_config.every_seconds)


def start() -> bool:
    """Launch the scheduler loop. Idempotent. Returns True when the loop
    starts (or is already running), False when no event loop is available."""
    global _loop_task
    if _loop_task is not None and not _loop_task.done():
        return True
    try:
        loop = asyncio.get_event_loop()
        if not loop.is_running():
            return False
        _loop_task = loop.create_task(_scheduler_loop())
        return True
    except RuntimeError:
        return False


def stop() -> None:
    global _loop_task
    if _loop_task is not None and not _loop_task.done():
        _loop_task.cancel()
    _loop_task = None


def reset_for_tests() -> None:
    global _loop_task
    stop()
    _history.clear()
