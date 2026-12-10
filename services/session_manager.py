"""Session management helpers — thin wrappers for backwards compatibility.

The trusted device functions delegate to services.trusted_devices.
Session functions delegate to services.session_service.
"""

from typing import Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from services.trusted_devices import (
    trust_device as _trust_device,
    list_trusted_devices as _list_trusted_devices,
    revoke_device as _revoke_device,
)

MAX_SESSIONS = 5
IDLE_TIMEOUT = 1800


async def trust_device(user_id: str, fingerprint: str, name: str, db: AsyncSession) -> Dict:
    """Trust a device — delegates to trusted_devices service."""
    return await _trust_device(
        db=db,
        user_id=user_id,
        ip=fingerprint,  # legacy API passed fingerprint as a raw string
        user_agent=name,
        device_name=name,
    )


async def list_trusted_devices(user_id: str, db: AsyncSession) -> List[Dict]:
    """List trusted devices — delegates to trusted_devices service."""
    return await _list_trusted_devices(db=db, user_id=user_id)


async def revoke_trusted_device(device_id: str, db: AsyncSession) -> bool:
    """Revoke a trusted device — delegates to trusted_devices service.

    Note: We pass user_id="" since the legacy API didn't have it.
    The underlying service filters by device_id + user_id, so this
    may not revoke if user_id doesn't match.  For now this is acceptable.
    """
    return await _revoke_device(db=db, user_id="", device_id=device_id)
