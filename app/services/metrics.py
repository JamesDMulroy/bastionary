"""System metrics service."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from models.user import User
from models.license import License
from models.product import Product
from models.audit import AuditLog
from models.app import App
from models.team import Team
from config import get_settings


async def get_metrics(db: AsyncSession) -> dict:
    """Return system-wide metrics."""
    settings = get_settings()

    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    active_users = (await db.execute(select(func.count(User.id)).where(User.is_active == True))).scalar() or 0
    total_licenses = (await db.execute(select(func.count(License.id)))).scalar() or 0
    active_licenses = (await db.execute(select(func.count(License.id)).where(License.status == "active"))).scalar() or 0
    total_products = (await db.execute(select(func.count(Product.id)))).scalar() or 0
    active_products = (await db.execute(select(func.count(Product.id)).where(Product.is_active == True))).scalar() or 0
    total_apps = (await db.execute(select(func.count(App.id)))).scalar() or 0
    total_teams = (await db.execute(select(func.count(Team.id)))).scalar() or 0
    total_audit_entries = (await db.execute(select(func.count(AuditLog.id)))).scalar() or 0

    db_url = settings.database_url
    db_type = "postgresql" if "postgresql" in db_url else "sqlite"

    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_licenses": total_licenses,
        "active_licenses": active_licenses,
        "total_products": total_products,
        "active_products": active_products,
        "total_apps": total_apps,
        "total_teams": total_teams,
        "total_audit_entries": total_audit_entries,
        "db_type": db_type,
    }
