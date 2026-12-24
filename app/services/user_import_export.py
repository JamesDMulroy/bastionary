"""User import/export service — bulk CSV/JSON import and export for admin users."""

import csv
import io
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.user import User
from utils.security import hash_password


EXPORT_FIELDS = [
    "id", "email", "username", "display_name", "is_active",
    "role", "created_at", "last_login",
]


async def export_users_csv(db: AsyncSession) -> str:
    """Export all users as CSV string."""
    result = await db.execute(select(User).order_by(User.id))
    users = result.scalars().all()

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=EXPORT_FIELDS)
    writer.writeheader()

    for user in users:
        row = {}
        for field in EXPORT_FIELDS:
            val = getattr(user, field, "")
            if isinstance(val, datetime):
                val = val.isoformat()
            row[field] = val if val is not None else ""
        writer.writerow(row)

    return output.getvalue()


async def export_users_json(db: AsyncSession) -> list[dict]:
    """Export all users as JSON-serializable list."""
    result = await db.execute(select(User).order_by(User.id))
    users = result.scalars().all()

    output = []
    for user in users:
        row = {}
        for field in EXPORT_FIELDS:
            val = getattr(user, field, "")
            if isinstance(val, datetime):
                val = val.isoformat()
            row[field] = val if val is not None else ""
        output.append(row)

    return output


async def import_users_csv(db: AsyncSession, csv_content: str) -> dict:
    """Import users from CSV string. Returns summary of results."""
    reader = csv.DictReader(io.StringIO(csv_content))
    created = 0
    skipped = 0
    errors = []

    for i, row in enumerate(reader, 1):
        email = row.get("email", "").strip()
        username = row.get("username", "").strip()

        if not email or not username:
            errors.append(f"Row {i}: missing email or username")
            skipped += 1
            continue

        # Check if user already exists
        existing = await db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            skipped += 1
            continue

        password = row.get("password", "")
        if not password:
            import secrets
            password = secrets.token_urlsafe(16)

        user = User(
            email=email,
            username=username,
            password_hash=hash_password(password),
            display_name=row.get("display_name", username),
            is_active=row.get("is_active", "true").lower() in ("true", "1", "yes"),
        )
        db.add(user)
        created += 1

    await db.flush()

    return {
        "created": created,
        "skipped": skipped,
        "errors": errors,
        "total_rows": created + skipped,
    }


async def import_users_json(db: AsyncSession, users_data: list[dict]) -> dict:
    """Import users from JSON array. Returns summary of results."""
    created = 0
    skipped = 0
    errors = []

    for i, data in enumerate(users_data, 1):
        email = data.get("email", "").strip()
        username = data.get("username", "").strip()

        if not email or not username:
            errors.append(f"Entry {i}: missing email or username")
            skipped += 1
            continue

        existing = await db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            skipped += 1
            continue

        password = data.get("password", "")
        if not password:
            import secrets
            password = secrets.token_urlsafe(16)

        user = User(
            email=email,
            username=username,
            password_hash=hash_password(password),
            display_name=data.get("display_name", username),
            is_active=data.get("is_active", True),
        )
        db.add(user)
        created += 1

    await db.flush()

    return {
        "created": created,
        "skipped": skipped,
        "errors": errors,
        "total_entries": created + skipped,
    }
