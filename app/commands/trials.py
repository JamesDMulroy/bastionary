"""Trial commands (TRIAL.CREATE, TRIAL.STATUS, TRIAL.EXTEND): one trial per user and app."""
import services.app as app_svc
from pydantic import BaseModel, Field
from services import trials
from utils.errors import NotFoundError, ValidationError

from commands.registry import registry

TRIAL_TIER, TRIAL_DAYS = "trial", 14


class TrialCreateParams(BaseModel):
    app_slug: str = Field(min_length=1, max_length=128)
    user_id: str | None = None
    tier: str = Field(TRIAL_TIER, min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    days: int = Field(TRIAL_DAYS, ge=1, le=365)


class TrialStatusParams(BaseModel):
    app_slug: str = Field(min_length=1, max_length=128)
    user_id: str | None = None


class TrialExtendParams(BaseModel):
    license_id: str = Field(min_length=1, max_length=64)
    days: int = Field(14, ge=1, le=365)


def _trial_dict(lic):
    def iso(value):
        return value.isoformat() + "Z" if value else None

    return {
        "id": lic.id, "user_id": lic.user_id, "app_id": lic.app_id, "key": lic.key,
        "tier": lic.tier, "status": lic.status, "purchase_type": lic.purchase_type,
        "is_trial": lic.is_trial, "trial_started_at": iso(lic.trial_started_at),
        "trial_ends_at": iso(lic.trial_ends_at), "expires_at": iso(lic.expires_at),
        "trial_extended_count": lic.trial_extended_count, "max_activations": lic.max_activations,
    }


def _target(user, target):
    if target != user.id and not user.is_superadmin:
        raise NotFoundError("User", target)
    return target


async def trial_create(db, user, **params):
    target = _target(user, params.get("user_id") or user.id)
    tier, days = params.get("tier", TRIAL_TIER), params.get("days", TRIAL_DAYS)
    if (tier, days) != (TRIAL_TIER, TRIAL_DAYS) and not user.is_superadmin:
        raise ValidationError("Only an administrator can choose a trial's tier or length")
    app = await app_svc.get_app(db, slug=params["app_slug"])
    return _trial_dict(await trials.create_trial(db, app_id=app.id, user_id=target,
                                                 tier=tier, days=days))


async def trial_status(db, user, **params):
    target = _target(user, params.get("user_id") or user.id)
    app = await app_svc.get_app(db, slug=params["app_slug"])
    return await trials.check_trial_status(db, user_id=target, app_id=app.id)


async def trial_extend(db, user, **params):
    return _trial_dict(await trials.extend_trial(db, license_id=params["license_id"], days=params["days"]))


registry.register("TRIAL.CREATE", trial_create, TrialCreateParams, auth_required=True,
                  description="Create a trial licence", category="TRIAL")
registry.register("TRIAL.STATUS", trial_status, TrialStatusParams, auth_required=True,
                  description="Check trial status", category="TRIAL")
registry.register("TRIAL.EXTEND", trial_extend, TrialExtendParams, auth_required=True,
                  permissions=["license.manage"], description="Extend a trial licence", category="TRIAL")
