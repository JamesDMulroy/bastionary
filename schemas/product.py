from pydantic import BaseModel, Field
from datetime import datetime


class ProductCreateParams(BaseModel):
    app_slug: str
    name: str
    slug: str
    tagline: str | None = None
    description: str | None = None
    version: str = "1.0.0"
    price_cents: int = Field(..., ge=0)
    currency: str = "usd"
    purchase_type: str = "one_time"
    billing_interval: str | None = None
    features: list[str] | None = None
    system_requirements: dict | None = None
    download_url: str | None = None
    download_filename: str | None = None
    download_size_bytes: int | None = None
    license_key_prefix: str | None = None  # per-product license-key branding (NXT-28)


class ProductUpdateParams(BaseModel):
    product_id: str | None = None
    slug: str | None = None
    name: str | None = None
    tagline: str | None = None
    description: str | None = None
    version: str | None = None
    price_cents: int | None = Field(None, ge=0)
    currency: str | None = None
    purchase_type: str | None = None
    billing_interval: str | None = None
    features: list[str] | None = None
    system_requirements: dict | None = None
    download_url: str | None = None
    download_filename: str | None = None
    download_size_bytes: int | None = None
    update_url: str | None = None
    changelog: str | None = None
    is_active: bool | None = None
    license_key_prefix: str | None = None  # per-product license-key branding (NXT-28)


class ProductGetParams(BaseModel):
    slug: str | None = None
    product_id: str | None = None


class ProductDeleteParams(BaseModel):
    product_id: str | None = None
    slug: str | None = None


class ProductListParams(BaseModel):
    is_active: bool | None = None
    purchase_type: str | None = None
    page: int = Field(1, ge=1)
    per_page: int = Field(50, ge=1, le=200)


class PublishUpdateParams(BaseModel):
    product_slug: str
    version: str
    download_url: str | None = None
    download_filename: str | None = None
    download_size_bytes: int | None = None
    changelog: str | None = None


class ProductOut(BaseModel):
    id: str
    app_id: str
    name: str
    slug: str
    tagline: str | None = None
    description: str | None = None
    version: str
    price_cents: int
    currency: str
    purchase_type: str
    billing_interval: str | None = None
    stripe_product_id: str | None = None
    stripe_price_id: str | None = None
    download_url: str | None = None
    download_size_bytes: int | None = None
    download_filename: str | None = None
    update_url: str | None = None
    changelog: str | None = None
    is_active: bool
    features: list | None = None
    system_requirements: dict | None = None
    license_key_prefix: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
