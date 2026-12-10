"""Product statistics service."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from models.product import Product
from models.license import License
from models.download import Download
from utils.errors import NotFoundError


async def get_product_stats(db: AsyncSession, product_slug: str) -> dict:
    """Get sales/usage stats for a product."""
    result = await db.execute(select(Product).where(Product.slug == product_slug))
    product = result.scalar_one_or_none()
    if not product:
        raise NotFoundError("Product", product_slug)

    total_licenses = (
        await db.execute(
            select(func.count(License.id)).where(License.app_id == product.app_id)
        )
    ).scalar() or 0

    active_licenses = (
        await db.execute(
            select(func.count(License.id)).where(
                License.app_id == product.app_id, License.status == "active"
            )
        )
    ).scalar() or 0

    total_downloads = (
        await db.execute(
            select(func.count(Download.id)).where(Download.product_id == product.id)
        )
    ).scalar() or 0

    revenue_cents = active_licenses * (product.price_cents or 0)

    return {
        "product_slug": product.slug,
        "product_name": product.name,
        "total_licenses": total_licenses,
        "active_licenses": active_licenses,
        "total_downloads": total_downloads,
        "revenue_cents": revenue_cents,
        "price_cents": product.price_cents,
    }
