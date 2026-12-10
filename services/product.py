"""Product service — CRUD for product catalog."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from models.product import Product
from models.app import App
from utils.errors import NotFoundError, ConflictError, ValidationError


async def _resolve_app(db: AsyncSession, app_slug: str) -> App:
    result = await db.execute(select(App).where(App.slug == app_slug))
    app = result.scalar_one_or_none()
    if not app:
        raise NotFoundError("App", app_slug)
    return app


async def create_product(
    db: AsyncSession,
    app_slug: str,
    name: str,
    slug: str,
    price_cents: int,
    tagline: str | None = None,
    description: str | None = None,
    version: str = "1.0.0",
    currency: str = "usd",
    purchase_type: str = "one_time",
    billing_interval: str | None = None,
    features: list | None = None,
    system_requirements: dict | None = None,
    download_url: str | None = None,
    download_filename: str | None = None,
    download_size_bytes: int | None = None,
    license_key_prefix: str | None = None,
) -> Product:
    app = await _resolve_app(db, app_slug)

    # Check slug uniqueness
    existing = await db.execute(select(Product).where(Product.slug == slug))
    if existing.scalar_one_or_none():
        raise ConflictError(f"Product slug already exists: {slug}")

    # Check app_id uniqueness (one product per app)
    existing_app = await db.execute(select(Product).where(Product.app_id == app.id))
    if existing_app.scalar_one_or_none():
        raise ConflictError(f"App '{app_slug}' already has a product")

    product = Product(
        app_id=app.id,
        name=name,
        slug=slug,
        tagline=tagline,
        description=description,
        version=version,
        price_cents=price_cents,
        currency=currency,
        purchase_type=purchase_type,
        billing_interval=billing_interval,
        features=features,
        system_requirements=system_requirements,
        download_url=download_url,
        download_filename=download_filename,
        download_size_bytes=download_size_bytes,
        license_key_prefix=license_key_prefix,
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


async def update_product(db: AsyncSession, product_id: str | None = None,
                         slug: str | None = None, **fields) -> Product:
    product = await get_product(db, slug=slug, product_id=product_id)
    updatable = [
        "name", "tagline", "description", "version", "price_cents", "currency",
        "purchase_type", "billing_interval", "features", "system_requirements",
        "download_url", "download_filename", "download_size_bytes", "update_url",
        "changelog", "is_active", "license_key_prefix",
    ]
    for field in updatable:
        if field in fields and fields[field] is not None:
            setattr(product, field, fields[field])

    # Allow updating slug if provided and different
    if "slug" in fields and fields["slug"] and fields["slug"] != product.slug:
        existing = await db.execute(select(Product).where(Product.slug == fields["slug"]))
        if existing.scalar_one_or_none():
            raise ConflictError(f"Product slug already exists: {fields['slug']}")
        product.slug = fields["slug"]

    await db.flush()
    await db.refresh(product)
    return product


async def get_product(db: AsyncSession, slug: str | None = None,
                      product_id: str | None = None) -> Product:
    if product_id:
        result = await db.execute(select(Product).where(Product.id == product_id))
    elif slug:
        result = await db.execute(select(Product).where(Product.slug == slug))
    else:
        raise ValidationError("Must provide slug or product_id")
    product = result.scalar_one_or_none()
    if not product:
        raise NotFoundError("Product", slug or product_id or "")
    return product


async def list_products(
    db: AsyncSession,
    is_active: bool | None = None,
    purchase_type: str | None = None,
    page: int = 1,
    per_page: int = 50,
) -> dict:
    query = select(Product)
    count_query = select(func.count(Product.id))

    if is_active is not None:
        query = query.where(Product.is_active == is_active)
        count_query = count_query.where(Product.is_active == is_active)
    if purchase_type:
        query = query.where(Product.purchase_type == purchase_type)
        count_query = count_query.where(Product.purchase_type == purchase_type)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(Product.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    items = result.scalars().all()

    return {"items": items, "total": total, "page": page, "per_page": per_page}


async def delete_product(db: AsyncSession, product_id: str | None = None,
                         slug: str | None = None) -> None:
    product = await get_product(db, slug=slug, product_id=product_id)
    await db.delete(product)
    await db.flush()


async def publish_update(
    db: AsyncSession,
    product_slug: str,
    version: str,
    download_url: str | None = None,
    download_filename: str | None = None,
    download_size_bytes: int | None = None,
    changelog: str | None = None,
) -> Product:
    product = await get_product(db, slug=product_slug)
    product.version = version
    if download_url:
        product.download_url = download_url
    if download_filename:
        product.download_filename = download_filename
    if download_size_bytes:
        product.download_size_bytes = download_size_bytes
    if changelog:
        product.changelog = changelog
    await db.flush()
    await db.refresh(product)
    return product
