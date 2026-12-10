"""Schemas for new Phase 4 commands."""

from pydantic import BaseModel


class LicenseTransferParams(BaseModel):
    license_id: str
    to_user_id: str


class ProductStatsParams(BaseModel):
    product_slug: str


class MetricsOut(BaseModel):
    total_users: int
    active_users: int
    total_licenses: int
    active_licenses: int
    total_products: int
    active_products: int
    total_apps: int
    total_teams: int
    total_audit_entries: int
    db_type: str
