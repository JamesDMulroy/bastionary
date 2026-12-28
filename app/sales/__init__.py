"""Optional licence sales. See docs/LICENCE-SALES.md.

Everything here is inert unless BASTION_SALES_ENABLED is true. Per-product
settings come from BASTION_SALES_PRODUCTS; nothing about any one product is
written in code.
"""

from __future__ import annotations

from utils.errors import BastionError

from config import get_settings


class SalesError(BastionError):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(code, message, status)


def sales_on() -> bool:
    return bool(get_settings().sales_enabled)


def require_sales() -> None:
    if not sales_on():
        raise SalesError("SALES_DISABLED", "Licence sales are not enabled on this server", 404)


def product_config(slug: str) -> dict:
    """The product's sales settings, or SALES_UNAVAILABLE when it is not sold here."""
    require_sales()
    cfg = (get_settings().sales_products or {}).get(slug)
    if not isinstance(cfg, dict):
        raise SalesError("SALES_UNAVAILABLE", "This product is not sold here", 404)
    return cfg
