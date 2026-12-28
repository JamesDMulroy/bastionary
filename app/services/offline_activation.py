"""Offline (air-gapped) activation: a machine-bound, signed licence file.

The licence owner (or a superadmin) brings the key and the machine's
fingerprint from the air-gapped install. The server records the activation,
using one of the licence's seats, and returns a .lic file signed with its
Ed25519 key, bound to that machine, with a grace period past expiry. The
install checks the file offline with the public key alone.
"""

from models.license import License
from models.user import User
from sqlalchemy import select
from tenancy import get_current_tenant
from utils.errors import NotFoundError

from config import get_settings
from services import license as license_svc
from services.license_file import MAX_GRACE_DAYS, generate_license_file, verify_license_file


async def _owned_by_key(db, key: str, requester) -> License:
    """The licence for this key if the requester may act on it; else NotFoundError.

    Checked before any change, and the same error for "no such key" and "not
    yours", so the reply is no existence oracle. Under a tenant scope a key of
    another tenant is not found either.
    """
    lic = (await db.execute(select(License).where(License.key == key))).scalar_one_or_none()
    tenant = get_current_tenant()
    if (lic is None
            or (tenant is not None and lic.tenant_id != tenant)
            or (not getattr(requester, "is_superadmin", False)
                and str(lic.user_id) != str(requester.id))):
        raise NotFoundError("License", key)
    return lic


async def activate_offline(db, *, key: str, machine_fingerprint: str, requester,
                           grace_days: int | None = None) -> dict:
    lic = await _owned_by_key(db, key, requester)
    grace = get_settings().offline_grace_days if grace_days is None else grace_days
    grace = max(0, min(MAX_GRACE_DAYS, int(grace)))
    activation = await license_svc.activate_license(db, key, machine_fingerprint)
    owner = await db.get(User, lic.user_id)
    expires = lic.expires_at.isoformat() if lic.expires_at else None
    content = generate_license_file(
        license_key=lic.key, user_email=owner.email if owner else "",
        product_slug=lic.app_id, tier=lic.tier, max_activations=lic.max_activations,
        expires_at=expires, machine=machine_fingerprint, grace_days=grace,
    )
    return {
        "license_file": {"content": content, "filename": f"{lic.key}.lic",
                         "machine": machine_fingerprint, "grace_days": grace,
                         "expires_at": expires},
        "activation": activation,
    }


async def deactivate_offline(db, *, key: str, machine_fingerprint: str, requester) -> dict:
    await _owned_by_key(db, key, requester)
    return await license_svc.deactivate_license(db, key, machine_fingerprint, requester)


def verify_offline(content: str, machine_fingerprint: str | None = None) -> dict:
    valid, payload = verify_license_file(content, machine=machine_fingerprint)
    if valid:
        status = "grace" if payload.get("in_grace") else "active"
    elif payload is None:
        status = "invalid"
    else:
        status = "wrong_machine" if payload.get("error") == "wrong_machine" else "expired"
    return {"valid": valid, "status": status, "payload": payload}
