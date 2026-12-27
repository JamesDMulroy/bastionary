"""Tenant scope: off by default, stamps new licences, refuses unscoped writes."""
import pytest

sa = pytest.importorskip("sqlalchemy")

from sqlalchemy.orm import Session  # noqa: E402

import tenancy  # noqa: E402
from models.license import License  # noqa: E402


def _session(tmp_path):
    engine = sa.create_engine(f"sqlite:///{tmp_path / 't.db'}")
    License.__table__.create(engine)
    return Session(engine)


def _lic(**kw):
    return License(user_id="u", app_id="a", key=kw.pop("key", "k1"), key_hash="h", **kw)


def test_scope_is_off_by_default_and_nests():
    assert tenancy.get_current_tenant() is None
    with tenancy.tenant_scope("t1"):
        assert tenancy.get_current_tenant() == "t1"
        with tenancy.tenant_scope("t2"):
            assert tenancy.get_current_tenant() == "t2"
        assert tenancy.get_current_tenant() == "t1"
    assert tenancy.get_current_tenant() is None


def test_no_scope_allows_null_tenant(tmp_path):
    tenancy.install_tenancy_guard()
    with _session(tmp_path) as s:
        s.add(_lic())
        s.flush()


def test_scope_stamps_new_licence(tmp_path):
    tenancy.install_tenancy_guard()
    with _session(tmp_path) as s, tenancy.tenant_scope("t1"):
        lic = _lic()
        s.add(lic)
        s.flush()
        assert lic.tenant_id == "t1"


def test_scope_refuses_a_cleared_tenant(tmp_path):
    tenancy.install_tenancy_guard()
    with _session(tmp_path) as s:
        lic = _lic(tenant_id="t1")
        s.add(lic)
        s.flush()
        with tenancy.tenant_scope("t1"):
            lic.tenant_id = None
            with pytest.raises(tenancy.TenancyViolationError):
                s.flush()


def test_scope_refuses_another_tenants_row(tmp_path):
    tenancy.install_tenancy_guard()
    with _session(tmp_path) as s, tenancy.tenant_scope("t1"):
        s.add(_lic(tenant_id="t2"))
        with pytest.raises(tenancy.TenancyViolationError):
            s.flush()


def test_install_is_idempotent():
    tenancy.install_tenancy_guard()
    tenancy.install_tenancy_guard()
    assert sa.event.contains(Session, "before_flush", tenancy._before_flush)
