"""Offline licence commands: LICENSE.ACTIVATE_OFFLINE, LICENSE.DEACTIVATE_OFFLINE, LICENSE.VERIFY_OFFLINE."""
from pydantic import BaseModel, Field
from services import offline_activation as offline
from services.license_file import MAX_GRACE_DAYS

from commands.registry import registry


class OfflineActivateParams(BaseModel):
    key: str = Field(min_length=1, max_length=255)
    machine_fingerprint: str = Field(min_length=1, max_length=255)
    grace_days: int | None = Field(default=None, ge=0, le=MAX_GRACE_DAYS)


class OfflineDeactivateParams(BaseModel):
    key: str = Field(min_length=1, max_length=255)
    machine_fingerprint: str = Field(min_length=1, max_length=255)


class OfflineVerifyParams(BaseModel):
    content: str = Field(min_length=1, max_length=20000)
    machine_fingerprint: str | None = Field(default=None, max_length=255)


async def offline_activate(db, user, **params):
    result = await offline.activate_offline(db, requester=user, **params)
    await db.commit()
    return result


async def offline_deactivate(db, user, **params):
    result = await offline.deactivate_offline(db, requester=user, **params)
    await db.commit()
    return result


async def offline_verify(db, user, **params):
    return offline.verify_offline(params["content"], params.get("machine_fingerprint"))


registry.register("LICENSE.ACTIVATE_OFFLINE", offline_activate, OfflineActivateParams,
                  auth_required=True, category="LICENSE",
                  description="Activate an air-gapped machine; returns a machine-bound signed licence file")
registry.register("LICENSE.DEACTIVATE_OFFLINE", offline_deactivate, OfflineDeactivateParams,
                  auth_required=True, category="LICENSE",
                  description="Release an air-gapped machine's activation")
registry.register("LICENSE.VERIFY_OFFLINE", offline_verify, OfflineVerifyParams,
                  auth_required=False, category="LICENSE",
                  description="Check a signed offline licence file (signature, machine, expiry and grace)")
