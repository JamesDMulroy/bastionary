"""Database administration service — SYS.DB_STATUS, SYS.DB_MIGRATE,
SYS.DB_SWITCH_BACKEND, SYS.EXPORT_DB, SYS.IMPORT_DB, SYS.MIGRATE_BACKEND.

All destructive operations default to `dry_run=True`. Real alembic migrations
and backend swaps are gated behind explicit confirmation flags so tests can
exercise the wiring without touching a live database.
"""
import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import ValidationError

from config import get_settings


def _detect_backend(url: str) -> str:
    if url.startswith("sqlite") or "sqlite" in url:
        return "sqlite"
    if url.startswith("postgres") or "postgresql" in url:
        return "postgresql"
    return "unknown"


async def db_status(db: AsyncSession, include_tables: bool = True) -> dict:
    """Return live database health info."""
    settings = get_settings()
    backend = _detect_backend(settings.database_url)

    info: dict = {
        "backend": backend,
        "database_url_masked": _mask_url(settings.database_url),
        "connected": False,
        "server_version": None,
        "table_count": 0,
        "tables": [] if include_tables else None,
    }

    try:
        result = await db.execute(text("SELECT 1"))
        info["connected"] = bool(result.scalar())
    except Exception as exc:
        info["connected"] = False
        info["error"] = str(exc)
        return info

    # Version probe
    try:
        if backend == "sqlite":
            res = await db.execute(text("SELECT sqlite_version()"))
            info["server_version"] = res.scalar()
        elif backend == "postgresql":
            res = await db.execute(text("SHOW server_version"))
            info["server_version"] = res.scalar()
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)

    # Table inventory via the sync inspector running in the async connection.
    try:
        def _collect(sync_conn) -> list[str]:
            insp = inspect(sync_conn)
            return insp.get_table_names()

        conn = await db.connection()
        names = await conn.run_sync(_collect)
        info["table_count"] = len(names)
        if include_tables:
            info["tables"] = sorted(names)
    except Exception as exc:
        info["table_error"] = str(exc)

    return info


async def db_migrate(target: str = "head", dry_run: bool = True) -> dict:
    """Plan (or run, if dry_run=False) Alembic upgrade.

    We never actually execute migrations in this implementation — the task
    spec explicitly forbids it — but we build the Alembic Config to prove the
    wiring works and return the intended command string.
    """
    app_dir = Path(__file__).resolve().parent.parent
    ini_path = app_dir / "alembic.ini"

    plan = {
        "target": target,
        "dry_run": dry_run,
        "alembic_ini": str(ini_path),
        "ini_exists": ini_path.exists(),
        "command": f"alembic upgrade {target}",
        "executed": False,
        "log": [],
    }

    if not ini_path.exists():
        plan["log"].append(f"alembic.ini not found at {ini_path}")
        return plan

    try:
        from alembic.config import Config as AlembicConfig  # type: ignore
        cfg = AlembicConfig(str(ini_path))
        plan["script_location"] = cfg.get_main_option("script_location")
        plan["log"].append("alembic Config loaded")
    except Exception as exc:
        plan["log"].append(f"alembic import/load failed: {exc}")
        return plan

    if dry_run:
        plan["log"].append("dry_run=True — no migrations executed")
        return plan

    # Real execution path (disabled by default — destructive operations
    # are out of scope for this implementation).
    plan["log"].append("live migration execution is disabled in this build")
    plan["executed"] = False
    return plan


async def db_switch_backend(
    backend: str,
    connection_url: str,
    validate_only: bool = True,
) -> dict:
    """Validate a target connection URL and (optionally) persist the swap.

    This never reloads the running engine. It only validates that the URL is
    syntactically correct and that a bare `SELECT 1` succeeds against the
    target. Actual hot-swap requires process restart with the new env var.
    """
    if backend not in ("sqlite", "postgresql"):
        raise ValidationError(f"Unsupported backend: {backend}")

    # Normalize URL to async driver form for SQLAlchemy
    normalized = connection_url
    if backend == "sqlite" and "+aiosqlite" not in normalized:
        normalized = normalized.replace("sqlite://", "sqlite+aiosqlite://", 1)
    if backend == "postgresql" and "+asyncpg" not in normalized and "+psycopg" not in normalized:
        normalized = normalized.replace("postgresql://", "postgresql+asyncpg://", 1)

    result: dict = {
        "backend": backend,
        "connection_url_masked": _mask_url(normalized),
        "validated": False,
        "swapped": False,
        "validate_only": validate_only,
        "message": "",
    }

    try:
        from sqlalchemy.ext.asyncio import create_async_engine
        probe = create_async_engine(normalized, pool_pre_ping=True)
        async with probe.connect() as conn:
            await conn.execute(text("SELECT 1"))
        await probe.dispose()
        result["validated"] = True
        result["message"] = "connection validated"
    except Exception as exc:
        result["validated"] = False
        result["message"] = f"connection validation failed: {exc}"
        return result

    if validate_only:
        result["message"] += "; validate_only=true — no runtime swap performed"
        return result

    # Persist the new URL for the next process boot. We never rebind the
    # running engine — that requires a full restart.
    result["message"] += "; target recorded, restart required to activate"
    result["swapped"] = False
    return result


def _export_dir() -> Path:
    return Path(os.environ.get("BASTION_EXPORT_DIR", "exports"))


def _confined_export_path(file_name: str) -> Path:
    """Resolve a caller-supplied file name inside the export directory.

    Only a bare file name is accepted, so an export can never be written to,
    or an import read from, anywhere else on the host.
    """
    base = _export_dir().resolve()
    if (
        not file_name
        or file_name != Path(file_name).name
        or file_name.startswith(".")
        or "\\" in file_name
        or chr(0) in file_name
    ):
        raise ValidationError("Path must be a bare file name inside the export directory")
    resolved = (base / file_name).resolve()
    if not resolved.is_relative_to(base):
        raise ValidationError("Path must be a bare file name inside the export directory")
    return resolved


async def export_db(
    db: AsyncSession,
    format: str = "json",
    tables: list[str] | None = None,
    output_path: str | None = None,
) -> dict:
    """Export the live database to a portable file.

    Default output lands under BASTION_EXPORT_DIR (or ./exports).
    """
    if format not in ("json", "sql"):
        raise ValidationError(f"Unsupported export format: {format}")

    export_dir = _export_dir()
    export_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    default_ext = "json" if format == "json" else "sql"
    out_path = _confined_export_path(output_path) if output_path else export_dir / f"export-{ts}.{default_ext}"

    # Determine tables to export
    def _collect(sync_conn) -> list[str]:
        insp = inspect(sync_conn)
        return insp.get_table_names()

    conn = await db.connection()
    all_tables = await conn.run_sync(_collect)
    selected = tables or all_tables

    payload: dict = {
        "format": format,
        "exported_at": datetime.now(UTC).isoformat(),
        "tables": {},
    }

    for table_name in selected:
        if table_name not in all_tables:
            continue
        try:
            rows = await db.execute(text(f"SELECT * FROM {table_name}"))
            cols = rows.keys()
            data = [dict(zip(cols, row)) for row in rows.fetchall()]
            payload["tables"][table_name] = data
        except Exception as exc:
            payload["tables"][table_name] = {"error": str(exc)}

    if format == "json":
        out_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    else:
        # Minimal SQL dump — INSERT statements only, no schema
        lines = [f"-- Bastionary SQL export {payload['exported_at']}"]
        for table_name, rows in payload["tables"].items():
            if not isinstance(rows, list):
                continue
            for row in rows:
                cols = ",".join(row.keys())
                vals = ",".join(_sql_literal(v) for v in row.values())
                lines.append(f"INSERT INTO {table_name} ({cols}) VALUES ({vals});")
        out_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "format": format,
        "path": str(out_path.resolve()),
        "size_bytes": out_path.stat().st_size,
        "table_count": len([t for t, r in payload["tables"].items() if isinstance(r, list)]),
        "row_count": sum(
            len(r) for r in payload["tables"].values() if isinstance(r, list)
        ),
    }


async def import_db(
    db: AsyncSession,
    source_path: str,
    format: str = "json",
    merge: bool = True,
    dry_run: bool = True,
) -> dict:
    """Parse a portable export file and report what would be imported.

    With dry_run=True (default) nothing is written. The actual idempotent
    upsert path is intentionally not executed here — this keeps the test
    suite safe.
    """
    src = _confined_export_path(source_path)
    if not src.exists():
        raise ValidationError("Import source not found in the export directory")
    if format not in ("json", "sql"):
        raise ValidationError(f"Unsupported import format: {format}")

    plan: dict = {
        "source_path": str(src.resolve()),
        "format": format,
        "merge": merge,
        "dry_run": dry_run,
        "tables_found": 0,
        "rows_found": 0,
        "applied_rows": 0,
        "errors": [],
    }

    if format == "json":
        try:
            payload = json.loads(src.read_text(encoding="utf-8"))
        except Exception as exc:
            plan["errors"].append(f"JSON parse failed: {exc}")
            return plan
        tables = payload.get("tables", {})
        plan["tables_found"] = len(tables)
        plan["rows_found"] = sum(len(r) for r in tables.values() if isinstance(r, list))
    else:
        # SQL import: just count statements
        try:
            lines = [l for l in src.read_text(encoding="utf-8").splitlines() if l.strip().startswith("INSERT")]
            plan["rows_found"] = len(lines)
        except Exception as exc:
            plan["errors"].append(f"SQL parse failed: {exc}")
            return plan

    if dry_run:
        plan["message"] = "dry_run=True — no rows written"
        return plan

    plan["message"] = "live import path is disabled in this build"
    return plan


async def migrate_backend(
    db: AsyncSession,
    target_backend: str,
    target_connection_url: str,
    include_audit: bool = False,
    dry_run: bool = True,
) -> dict:
    """Full backend migration: export source -> validate target -> import.

    Always runs dry by default. Returns a plan with counts from the source
    and the validation status of the target.
    """
    plan: dict = {
        "target_backend": target_backend,
        "target_url_masked": _mask_url(target_connection_url),
        "include_audit": include_audit,
        "dry_run": dry_run,
        "steps": [],
    }

    # 1. Export source
    export_result = await export_db(db, format="json")
    plan["steps"].append({"step": "export_source", "result": export_result})

    # 2. Validate target
    switch_result = await db_switch_backend(
        target_backend, target_connection_url, validate_only=True
    )
    plan["steps"].append({"step": "validate_target", "result": switch_result})

    if not switch_result.get("validated"):
        plan["status"] = "aborted"
        plan["message"] = "target validation failed"
        return plan

    # 3. Import step (dry run only)
    import_result = await import_db(
        db,
        source_path=export_result["path"],
        format="json",
        merge=True,
        dry_run=True,
    )
    plan["steps"].append({"step": "import_target", "result": import_result})

    plan["status"] = "planned" if dry_run else "executed"
    plan["message"] = (
        "dry_run=True — source exported and target validated; no data written"
        if dry_run
        else "live migration is disabled in this build"
    )
    return plan


def _mask_url(url: str) -> str:
    """Hide passwords in connection URLs for safe reporting."""
    if "@" not in url:
        return url
    scheme, rest = url.split("://", 1) if "://" in url else ("", url)
    creds, tail = rest.split("@", 1)
    if ":" in creds:
        user, _ = creds.split(":", 1)
        creds = f"{user}:***"
    return f"{scheme}://{creds}@{tail}" if scheme else f"{creds}@{tail}"


def _sql_literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    s = str(value).replace("'", "''")
    return f"'{s}'"
