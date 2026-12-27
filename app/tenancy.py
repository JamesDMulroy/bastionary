"""Request-scoped tenant, and a flush-time guard for tenant-scoped rows.

A surface that acts for one tenant (a payment webhook, a seller's admin call)
wraps its work in ``with tenant_scope(tenant_id):``. While a scope is active,
every new or changed row in a tenant-scoped table is checked before flush: a
new row with no tenant takes the current one, and a row with no tenant or
another tenant's id is refused. With no scope active the guard does nothing,
so single-tenant installs, tests and seed data are unaffected.

Today only the payment webhook opens a scope. Administrator commands run
without one on purpose: an install has one operator, ``license.manage`` covers
every tenant, and there is no per-seller administrator to fence in. The tenant
checks in the licence and trial commands take effect once a surface acts for a
single tenant.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import event
from sqlalchemy.orm import Session

TENANT_SCOPED_TABLES = frozenset({"licenses"})

_current_tenant: ContextVar[str | None] = ContextVar("current_tenant", default=None)


class TenancyViolationError(RuntimeError):
    """A tenant-scoped row would be saved outside the active tenant."""


def get_current_tenant() -> str | None:
    return _current_tenant.get()


@contextmanager
def tenant_scope(tenant_id: str | None) -> Iterator[None]:
    token = _current_tenant.set(tenant_id or None)
    try:
        yield
    finally:
        _current_tenant.reset(token)


def _check(instance, tenant: str, is_new: bool) -> None:
    table = getattr(instance, "__table__", None)
    if table is None or table.name not in TENANT_SCOPED_TABLES:
        return
    current = getattr(instance, "tenant_id", None)
    if current is None and is_new:
        instance.tenant_id = tenant
        return
    if current != tenant:
        raise TenancyViolationError(
            f"Refusing to save a {table.name} row outside tenant scope; "
            "scope this write to the current tenant."
        )


def _before_flush(session: Session, flush_context, instances) -> None:
    tenant = _current_tenant.get()
    if not tenant:
        return
    for instance in session.new:
        _check(instance, tenant, True)
    for instance in session.dirty:
        _check(instance, tenant, False)


def install_tenancy_guard() -> None:
    """Register the guard on every ORM session (async sessions use this class)."""
    if not event.contains(Session, "before_flush", _before_flush):
        event.listen(Session, "before_flush", _before_flush)
